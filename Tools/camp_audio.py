"""Writes Art/genesis/camp/Fire.wav: a six second loop of a small wood fire, made from noise. python3 Tools/camp_audio.py"""
import wave
from pathlib import Path
import numpy as np
RATE, SECONDS = 44100, 6
rng, n = np.random.default_rng(12), RATE * SECONDS
def band(low, high):   # noise between two pitches; made on the circle, so the loop has no seam
    f = np.fft.rfft(rng.normal(0, 1, n)); hz = np.fft.rfftfreq(n, 1 / RATE)
    x = np.fft.irfft(f * ((hz > low) & (hz < high)), n)
    return x / np.abs(x).max()
t = np.arange(n) / n * 2 * np.pi
x = band(40, 320) * .34 * (1 + .35 * np.sin(5 * t) + .2 * np.sin(13 * t + 1)) + band(900, 5000) * .05
snap = band(1200, 9000)
for _ in range(85):    # crackle: many small, a few loud
    at, size = rng.integers(0, n), rng.pareto(2.2) * .09
    long = int(RATE * rng.uniform(.002, .014)); i = (at + np.arange(long)) % n
    x[i] += snap[i] * min(size, .8) * np.exp(-np.linspace(0, 6, long))
with wave.open(str(Path(__file__).resolve().parents[1] / 'Art/genesis/camp/Fire.wav'), 'wb') as w:
    w.setparams((1, 2, RATE, 0, 'NONE', 'NONE')); w.writeframes((np.tanh(x) * 30000).astype('<i2').tobytes())
