"""The sound of the factory and the music, all made here from sines and noise, so nothing is licensed from anyone:
Art/genesis/machine/Loop<machine>.flac (seamless loops, mono) and Art/genesis/machine/Music*.flac (three pieces, stereo, each with an end).
  python3 Tools/machine_audio.py        needs: numpy scipy soundfile.   With the word drone only that one is made.   Then run Tools/audio_import.py."""
import sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import fftconvolve
out = Path(__file__).resolve().parents[1] / 'Art/genesis/machine'; out.mkdir(parents=True, exist_ok=True)
RATE = 32000
rng = np.random.default_rng(42)

# ---- loops. Everything in them repeats a whole number of times, noise included, so the end runs into the start.
def noise(n, lo, hi, tilt=0):
    f = np.fft.rfftfreq(n, 1 / RATE)
    a = np.where((f > lo) & (f < hi), np.maximum(f, 20.) ** -tilt, 0) * np.exp(-(np.minimum(f - lo, 0) / 50) ** 2)
    y = np.fft.irfft(a * np.exp(2j * np.pi * rng.random(len(f))), n)
    return y / np.abs(y).max()
class Loop:
    def __init__(self, seconds): self.n = int(RATE * seconds); self.len = seconds; self.t = np.arange(self.n) / RATE; self.y = np.zeros(self.n)
    def tone(self, f, loud, wobble=0): # the pitch nearest f that closes the loop
        f = max(1, round(f * self.len)) / self.len
        self.y += loud * np.sin(2 * np.pi * f * self.t + wobble * np.sin(2 * np.pi * self.t / self.len * 3)); return self
    def hiss(self, lo, hi, loud, tilt=0, beat=0, depth=0, sharp=1):
        env = 1 if not beat else 1 - depth + depth * (.5 + .5 * np.sin(2 * np.pi * round(beat * self.len) / self.len * self.t)) ** sharp
        self.y += loud * noise(self.n, lo, hi, tilt) * env; return self
    def hit(self, at, seconds, make, loud): # a sound at a moment, wrapped round the end
        m = int(seconds * RATE); s = make(np.arange(m) / RATE); i = (int(at * RATE) + np.arange(m)) % self.n
        np.add.at(self.y, i, loud * s); return self
    def save(self, name, loud=.5):
        y = np.tanh(self.y / np.sqrt(np.mean(self.y ** 2)) * .22)
        sf.write(out / f'Loop{name}.flac', y / np.abs(y).max() * loud, RATE, subtype='PCM_16')
clank = lambda *fs, damp=18: lambda t: sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t * damp * (1 + .5 * i)) for i, f in enumerate(fs)) / len(fs)
thump = lambda f, damp=22: lambda t: np.sin(2 * np.pi * f * t * np.exp(-t * 3)) * np.exp(-t * damp)
puff = lambda lo, hi, damp: lambda t: noise(max(len(t), 64), lo, hi)[:len(t)] * np.exp(-t * damp) * np.minimum(1, t * 90)

x = Loop(4).tone(48, .5).tone(96, .35).tone(143, .2).hiss(150, 2600, .7, .5, 11, .55).hiss(2500, 7000, .1, 0, 5.5, .8, 3)
for k in range(8): x.hit(k * .5 + rng.uniform(-.03, .03), .25, puff(700, 4200, 26), .5) # stone breaking under the drill
x.save('Miner')
x = Loop(6).hiss(25, 420, 1, .75).hiss(300, 1800, .16, .4, 1.3, .5).tone(41, .16)
for k in range(17): x.hit(rng.uniform(0, 6), .05, puff(1200, 6000, 90), rng.uniform(.1, .35)) # the fire spits
x.save('Smelter')
x = Loop(3).tone(50, .16).tone(100, .12).hiss(80, 600, .12, .5)
x.hit(.35, .5, puff(900, 6000, 9), .3).hit(1.1, .6, thump(62, 9), 2.2).hit(1.1, .5, clank(410, 1130, 1870, 2790), .8).hit(1.75, .7, puff(1500, 8000, 6), .3)
x.save('Press', .7)
x = Loop(4).tone(100, .12).tone(200, .06).hiss(200, 900, .06, .3)
for a, f in ((.2, 620), (.95, 760), (1.9, 540), (2.6, 700), (3.2, 880)):
    x.hit(a, .42, lambda t, f=f: np.sin(2 * np.pi * np.cumsum(f * (1 + .5 * np.sin(np.pi * t / .42))) / RATE) * np.sin(np.pi * t / .42) ** .5 * .3 + .1 * noise(len(t), 1500, 5000) * np.sin(np.pi * t / .42), .5)
    x.hit(a + .44, .12, clank(1900, 3100, 4700, damp=50), .55)
x.save('Assembler')
x = Loop(2.4).tone(49, .3).tone(98, .2)
for k in range(4): x.hit(.1 + .6 * k, .4, thump(85, 14), 1).hit(.32 + .6 * k, .3, puff(250, 1500, 13), .5)
x.save('Pump')
x = Loop(6.6).tone(37, .3).tone(74, .25).hiss(60, 500, .3, .5, 2, .4)
for k in range(2):
    x.hit(.4 + 3.3 * k, 1.1, lambda t: np.sin(2 * np.pi * np.cumsum(210 + 60 * np.sin(np.pi * t / 1.1) + 12 * np.sin(2 * np.pi * 23 * t)) / RATE) * np.sin(np.pi * t / 1.1) * (.6 + .4 * np.sin(2 * np.pi * 46 * t)), .35) # the beam creaks
    x.hit(2.0 + 3.3 * k, .5, clank(190, 505, 930, damp=9), .8)
x.save('OilRig')
Loop(5).hiss(900, 7500, .35, .3).hiss(60, 700, .6, .6, .6, .4).tone(60, .2).tone(119, .16).tone(181, .06).save('Refinery', .42)
Loop(5).tone(50, .5, .3).tone(100, .42).tone(150, .15).tone(300, .06).hiss(40, 900, .55, .6).hiss(2000, 6000, .06, 0, .8, .7).save('CoalGen')
x = Loop(2).tone(27, .3).hiss(60, 1500, .16, .4)
for k in range(28): x.hit(k / 14, .09, thump(58 + 9 * (k % 4), 34), 1.1 if k % 4 else 1.4).hit(k / 14, .06, puff(250, 2400, 60), .32) # fourteen strokes a second
x.save('FuelGen')
x = Loop(3.8).tone(33, .1)
for k in range(3): x.hit(3.8 / 3 * k, 1.2, lambda t: noise(len(t), 90, 900, .5) * np.sin(np.pi * t / 1.2) ** 3, 1) # three blades going by
x.hiss(150, 600, .1, .3).save('Windmill', .4)
Loop(5).hiss(150, 4200, .5, .55).tone(233, .06).tone(466, .05).tone(700, .025).tone(118, .1).tone(8200, .004).save('Server', .35)
x = Loop(3).hiss(80, 1400, .3, .6).tone(55, .14).tone(110, .1)
for k in range(12): x.hit(k * .25 + .01, .05, clank(900, 1500, damp=80), .16)
x.save('Belt', .35)

# ---- music. Slow pieces for a long game: soft felt-piano notes, a pad under them and a big empty room. Each ends; the
# game waits a while and plays the next.
MR = 44100
def note(midi, seconds, loud):
    f = 440 * 2 ** ((midi - 69) / 12); t = np.arange(int(seconds * MR)) / MR
    y = sum(np.sin(2 * np.pi * f * k * np.sqrt(1 + .0004 * k * k) * t + rng.uniform(0, 6)) * np.exp(-t * (.55 + .33 * k) * (f / 260) ** .35) / k ** 1.75 for k in range(1, 9))
    y += .05 * rng.normal(0, 1, len(t)) * np.exp(-t * 70) # the felt
    return loud * y * np.minimum(1, t * 160) * np.minimum(1, (seconds - t) * 3)
def pad(midis, seconds, loud):
    t = np.arange(int(seconds * MR)) / MR; y = np.zeros((len(t), 2))
    for m in midis:
        f = 440 * 2 ** ((m - 69) / 12)
        for side in (0, 1):
            for d in (-.0025, .0011, .003): y[:, side] += sum(np.sin(2 * np.pi * f * k * (1 + d * (1 if side else -1)) * t + rng.uniform(0, 6)) / k ** 2.3 for k in (1, 2, 3))
    return loud * y * (np.sin(np.pi * np.clip(t / seconds, 0, 1)) ** .8)[:, None] * (1 + .12 * np.sin(2 * np.pi * .13 * t))[:, None]
room_t = np.arange(int(3.6 * MR)) / MR
room = np.stack([np.convolve(rng.normal(0, 1, len(room_t)), np.ones(5) / 5, 'same') * np.exp(-room_t * 1.75) * np.minimum(1, room_t * 60) for _ in (0, 1)], 1)
# Last, so that the sounds above stay as they are: four small propellers, a little out of step.
if 'drone' in sys.argv: rng = np.random.default_rng(77); Loop(4).tone(182, .5, .5).tone(187.5, .42, .8).tone(364, .3, .7).tone(377, .22, .4).tone(561, .1).tone(748, .06).hiss(500, 6000, .3, .3, 12, .35).save('Drone', .42); sys.exit()

def piece(name, beat, chords, bars, density, high):
    """chords: a bass note and the notes above it, a bar of eight beats each; the tune walks through the chord's own notes and the scale."""
    length = int((len(chords) * bars * 8 * beat + 8) * MR); y = np.zeros((length, 2)); last = high
    def put(s, at, pan):
        i = int(at * MR); s = s[:max(0, length - i)]
        y[i:i + len(s)] += s if s.ndim == 2 else s[:, None] * np.array([np.sqrt(1 - pan), np.sqrt(pan)])
    for b in range(bars * len(chords)):
        bass, tones = chords[b % len(chords)]; at = b * 8 * beat; edge = min(1, (b + 1) / 3, (bars * len(chords) - b) / 2)
        put(pad([bass + 12] + tones, 8 * beat + 3, .055 * edge), at, .5)
        put(note(bass, 6, .5 * edge), at + rng.uniform(0, .02), .4)
        for k, m in enumerate(tones): put(note(m, 4.5, .22 * edge), at + beat * (1 + k) + rng.uniform(-.02, .02), .35 + .1 * k)
        if b < 2: continue
        for k in range(8):
            if rng.random() > density or (k == 7 and b % 4 == 3): continue
            pool = [m + 12 * o for m in tones for o in (0, 1, 2)]
            near = sorted(pool, key=lambda m: abs(m - last) + rng.uniform(0, 5) + (abs(m - high) > 9) * 9); last = near[0 if near[0] != last else 1]
            put(note(last, 4, rng.uniform(.22, .4) * edge), at + k * beat + rng.uniform(-.015, .03), rng.uniform(.4, .7))
    wet = np.stack([fftconvolve(y[:, i], room[:, i])[:length] for i in (0, 1)], 1)
    y = y / np.abs(y).max() + .55 * wet / np.abs(wet).max()
    y *= np.minimum(1, (length - np.arange(length)) / (5 * MR))[:, None]
    sf.write(out / f'{name}.flac', y / np.abs(y).max() * .6, MR, subtype='PCM_16')
    print(name, round(length / MR), 's')
if __name__ == '__main__':
    piece('Music', .62, [(45, [57, 60, 64]), (41, [57, 60, 65]), (48, [55, 60, 64]), (43, [55, 59, 62])], 5, .42, 76)            # morning in the valley
    piece('Music2', .74, [(38, [53, 57, 60]), (46, [53, 58, 62]), (41, [57, 60, 64]), (48, [55, 58, 64])], 4, .32, 72)          # evening, slower and lower
    piece('Music3', .5, [(40, [55, 59, 62]), (48, [55, 60, 64]), (43, [55, 59, 66]), (50, [57, 62, 66]), (45, [57, 60, 64]), (47, [54, 59, 62])], 4, .6, 79)  # the machines have found their step
