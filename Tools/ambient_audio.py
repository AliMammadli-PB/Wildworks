"""Render the forest ambience and the background music: Birds, Leaves and Music loops, as WAV into Art/genesis.
Everything is synthesised here from sines and noise, so nothing is licensed from anyone. Requires numpy.
Then: UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=Tools/ambient_import.py"""
import wave
from pathlib import Path
import numpy as np
out = Path(__file__).resolve().parents[1]/'Art/genesis'
rate = 44100
rng = np.random.default_rng(7)
def save(name, x):
    x = x/np.abs(x).max()*26000
    with wave.open(str(out/(name+'.wav')), 'wb') as w:
        w.setparams((1, 2, rate, 0, 'NONE', 'NONE'))
        w.writeframes(x.astype('<i2').tobytes())
def smooth(x, n): return np.convolve(x, np.ones(n)/n, 'same')

# Birds: 30 s of calls from four made-up species. No call crosses the end, so the loop has no seam.
birds = np.zeros(rate*30)
def note(at, seconds, f0, f1, loud, flutter=0):
    n = int(seconds*rate); t = np.arange(n)/rate
    f = f0+(f1-f0)*(t/seconds)**.7+flutter*np.sin(2*np.pi*34*t)
    tone = np.sin(2*np.pi*np.cumsum(f)/rate)*np.sin(np.pi*t/seconds)**1.5
    i = int(at*rate); birds[i:i+n] += loud*tone[:len(birds)-i]
t = .6
while t < 28.5:
    kind = rng.integers(4); loud = rng.uniform(.25, 1)
    if kind == 0:                                   # a trill of short rising notes
        f = rng.uniform(3200, 4600)
        for k in range(rng.integers(4, 9)): note(t+k*.085, .06, f, f*1.25, loud)
    elif kind == 1:                                 # two falling whistles
        f = rng.uniform(2300, 3100)
        note(t, .32, f*1.3, f, loud); note(t+.42, .38, f*1.2, f*.85, loud*.8)
    elif kind == 2:                                 # a warble
        note(t, .55, rng.uniform(2800, 3600), rng.uniform(3300, 4200), loud, 320)
    else:                                           # three chips, far away
        f = rng.uniform(5200, 6400)
        for k in range(3): note(t+k*.16, .04, f, f*.9, loud*.5)
    t += rng.uniform(.9, 3.2)
# save("Birds", birds)   # replaced by Nox Sound's forest recording (CC0); Leaves likewise. Only Music is still made here.

# Leaves: wind in the canopy. Hissing noise that swells and dies on a rhythm that fits the loop exactly.
n = rate*10; x = rng.normal(0, 1, n); p = np.arange(n)/n*2*np.pi
hiss = smooth(x, 3)-smooth(x, 40)
# save('Leaves', hiss*(.45+.3*np.sin(p-1)+.2*np.sin(3*p)+.1*np.sin(7*p+2)))

# Music: a slow pad over four chords, 16 s each, with a few soft plucked notes. Chords cross-fade round the end.
n = rate*64; t = np.arange(n)/rate; music = np.zeros(n)
chords = [(110, 164.81, 261.63, 329.63), (87.31, 174.61, 261.63, 349.23), (130.81, 196, 261.63, 392), (98, 146.83, 246.94, 392)]
for c, notes in enumerate(chords):
    d = np.abs((t-(c*16+8)+32) % 64-32)             # seconds from the middle of this chord, round the loop
    env = np.clip(1-(d-6)/4, 0, 1)**2               # full for 12 s, 4 s fades that overlap the neighbours
    for f in notes:
        for detune in (-.35, 0, .35):
            music += env*(np.sin(2*np.pi*(f+detune)*t)+.25*np.sin(2*np.pi*2*(f+detune)*t))*(.9+.1*np.sin(2*np.pi*t/8))
scale = [440, 523.25, 587.33, 659.25, 783.99, 880]
for at in np.arange(3, 60, 4.0):
    f = scale[rng.integers(len(scale))]; i = int((at+rng.uniform(-.4, .4))*rate); m = min(rate*5, n-i); u = np.arange(m)/rate
    music[i:i+m] += 2.2*np.sin(2*np.pi*f*u)*np.exp(-u*1.3)*np.minimum(u*60, 1)
save('Music', music)
print('ok')
