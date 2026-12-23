"""Measures what the ear heard: a wav recorded by the game with -wwlisten=30,8,name (Saved/BouncedWavFiles/name.wav). For every quarter second:
how loud, which side (-1 all left, +1 all right), how much of it is high notes. So a tree that falls to the left can be shown to be
heard on the left, and a far one to be softer, duller and later than a near one.
python Tools/listen.py <file.wav> [more files]   (numpy soundfile)"""
import sys
import numpy as np, soundfile as sf

for name in sys.argv[1:]:
    a, sr = sf.read(name, always_2d=True); a = a if a.shape[1] > 1 else a.repeat(2, 1)
    l, r, n = a[:, 0], a[:, 1], sr // 4
    print(f'{name}: {len(a) / sr:.1f} s, peak {20 * np.log10(max(np.abs(a).max(), 1e-6)):.1f} dB')
    print('  second   loud dB    side   above 2 kHz')
    for i in range(0, len(a) - n + 1, n):
        L, R = (l[i:i + n] ** 2).mean() + 1e-12, (r[i:i + n] ** 2).mean() + 1e-12
        s = np.abs(np.fft.rfft(a[i:i + n, :2].sum(1) * np.hanning(n))) ** 2; q = np.fft.rfftfreq(n, 1 / sr)
        print(f'  {i / sr:6.2f}  {10 * np.log10((L + R) / 2):8.1f}  {(R - L) / (R + L):+6.2f}  {s[q > 2000].sum() / max(s.sum(), 1e-12):8.0%}')
