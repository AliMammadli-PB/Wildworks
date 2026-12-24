"""The voices of the big miner (Art/blender/bigdrill.py) and a fuller one for the belts, as seamless loops: Art/audio/real/LoopDrill, LoopCrusher and LoopBelt .flac.
  python3 Tools/drill_audio.py        needs numpy, scipy and soundfile; then Tools/real_import.py.
Recordings from the CC0 libraries of archive_audio.py (which fetches them), with rock grinding under the auger made here from noise. All that repeats does so a whole number of times."""
import numpy as np
import archive_audio as A, real_audio as R

SR = R.RATE; rng = np.random.default_rng(9)
def cycle(n, lo, hi, tilt=.5):   # noise that closes on itself
    q = np.fft.rfftfreq(n, 1 / SR); a = np.where((q > lo) & (q < hi), np.maximum(q, 20.) ** -tilt, 0); y = np.fft.irfft(a * np.exp(2j * np.pi * rng.random(len(q))), n); return y / np.sqrt((y ** 2).mean())
def swell(n, times, low, sharp=1.): return low + (1 - low) * (.5 + .5 * np.sin(2 * np.pi * times * np.arange(n) / n)) ** sharp
def fit(y, n, blend=.6):   # a recording made n long, its end laid over its start
    b = int(blend * SR); y = y[:n + b, 0].copy(); assert len(y) == n + b, 'the recording is too short'; t = np.linspace(0, np.pi / 2, b); y[:b] = y[:b] * np.sin(t) + y[n:] * np.cos(t); y = y[:n]; return y / np.sqrt((y ** 2).mean())
def part(name, at, n): return fit(A.sound(name)[int(at * SR):], n)
def low(y, hz): return R.band(y[:, None], 30, hz)[:, 0]
def drop(y, hit, at, gain):   # a sound at a moment, wrapped round the end
    i = (int(at * SR) + np.arange(len(hit))) % len(y); np.add.at(y, i, hit * gain)
def keep(name, y, loud):
    y = R.band(y[:, None], 45, 15000); y = y * 10 ** ((loud - R.heard(y)) / 20); peak = np.abs(y).max()
    if peak > .85: y = np.tanh(y / peak * 1.6) / np.tanh(1.6) * .85
    R.save(name, y)

def stones():   # the four falls of the recording, one by one
    a = A.sound('stones')[:, 0]; e = R.loudness(a[:, None], 10); out = []
    i = 0
    while i < len(e):
        if e[i] > .22 * e.max(): x = max(0, i * SR // 100 - 300); s = a[x:x + int(1.1 * SR)]; out.append(s * np.minimum(1, np.linspace(6, 0, len(s))) / np.abs(s).max()); i += 130
        else: i += 1
    return out

def main():
    falls = stones()
    # the auger in the rock: nine seconds of motor under load, and the grinding that comes and goes as it turns
    n = int(8.6 * SR); y = .55 * part('builder', 4, n) + .42 * low(part('drum', 6, n), 900)
    y += cycle(n, 180, 2600, .7) * swell(n, 7, .30, 1.4) * .62 + cycle(n, 1800, 7000, .3) * swell(n, 14, .10, 3) * .16 + cycle(n, 60, 190, .4) * swell(n, 7, .5) * .55
    t = np.arange(n) / SR; y += .16 * np.sin(2 * np.pi * round(104 * 8.6) / 8.6 * t + .8 * np.sin(2 * np.pi * 7 * t / 8.6))
    for k in range(46): s = cycle(int(.05 * SR), 700, 5200, .4) * np.exp(-np.arange(int(.05 * SR)) / SR * 85); drop(y, s, rng.uniform(0, 8.6), rng.uniform(.25, .9))   # chips that jump
    keep('LoopDrill', y, -25)
    # the crusher: hard things ground between iron, its heavy wheel, and the stones that fall into it
    n = int(9.2 * SR); y = .62 * part('grinder', 14, n) + .55 * low(part('drum', 3, n), 1400) * swell(n, 11, .6)
    for k in range(13): s = falls[k % len(falls)]; q = rng.uniform(.8, 1.7); s = np.interp(np.arange(0, len(s) - 1, q), np.arange(len(s)), s); drop(y, s, k * 9.2 / 13 + rng.uniform(-.2, .2), rng.uniform(1.6, 3.4))
    keep('LoopCrusher', y, -25)
    # the belt: the old recording, and the rollers that tick under it
    n = int(10 * SR); y = .8 * part('belt', 24, n) + cycle(n, 90, 420, .6) * swell(n, 9, .7) * .35
    for k in range(52): m = int(.07 * SR); g = np.arange(m) / SR; drop(y, np.sin(2 * np.pi * 410 * g) * np.exp(-g * 60) + .5 * np.sin(2 * np.pi * 1130 * g) * np.exp(-g * 90), k * 10 / 52, .5 if k % 4 else .85)
    keep('LoopBelt', y, -25)

if __name__ == '__main__': main()
