"""What is heard at the domino table: a tile put down on the wood with a knock, a tile set on its edge or picked up, all of them stirred.
  python Tools/domino_audio.py        writes Art/audio/real/domino_put_000..4, domino_tick_000..3, domino_mix_000..3 (.flac); Tools/real_import.py brings them in
Everything is made here from sines and noise, with the struck body of chess_audio.py: no recording, nothing from outside."""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf
sys.path.insert(0, str(Path(__file__).resolve().parent))
from chess_audio import OUT, R, band, ease, knock

def onto(x, q, at, k=1.): # a sound laid into another
    i = int(at * R); q = q[:max(0, len(x) - i)]; x[i:i + len(q)] += q * k
def tile(r, k=1.): # bone on ebony: small, hard and short; high tones, almost no ring
    return knock(((1480, .55 * k, .010), (2650, .60 * k, .007), (4300, .42 * k, .0045), (6900, .20 * k, .003)), .12, r, .0009)
def wood(r): # the top of the table answers, an inch of oak on a frame
    return knock(((128, .9, .045), (243, .8, .034), (465, .45, .020), (905, .25, .010)), .34, r, .0016)
def put(seed): # one edge first, then flat
    r = np.random.default_rng(seed); x = np.zeros(int(.40 * R)); flat = r.uniform(.007, .016)
    onto(x, tile(r), 0, .45); onto(x, tile(r), flat, 1.); onto(x, wood(r), flat, 1.1); onto(x, tile(r), flat + r.uniform(.022, .034), .13); return x
def tick(seed): # set on its edge, or against its neighbour
    r = np.random.default_rng(seed); x = np.zeros(int(.20 * R)); onto(x, tile(r), 0, .8); onto(x, wood(r), 0, .22); onto(x, tile(r), r.uniform(.018, .040), .30); return x
def mix(seed): # face down they slide over the wood under two palms, and knock against one another
    r = np.random.default_rng(seed); long = r.uniform(.75, .95); n = int(long * R); t = np.arange(n) / R; swell = ease(t / .12) * (1 - ease((t - long + .28) / .26))
    x = band(r.standard_normal(n), 260, 2600) * swell * (.30 + .16 * np.sin(2 * np.pi * r.uniform(2.6, 3.6) * t + r.uniform(0, 6)))
    for at in np.sort(r.uniform(.03, long - .16, 30)): onto(x, tile(r), at, r.uniform(.15, .75) * swell[int(at * R)])
    onto(x, wood(r), .02, .15); return x
if __name__ == '__main__':
    for name, make, n, peak in (('put', put, 5, .80), ('tick', tick, 4, .55), ('mix', mix, 4, .60)):
        for i in range(n):
            x = make(700 * n + i); k = int(.012 * R); x = np.tanh(x / np.abs(x).max() * 1.2); x[-k:] *= np.linspace(1, 0, k); x *= peak / np.abs(x).max(); sf.write(OUT / f'domino_{name}_{i:03d}.flac', x, R, subtype='PCM_16'); print(f'domino_{name}_{i:03d}: {len(x) / R:.2f} s, loudness {20 * np.log10(np.sqrt((x ** 2).mean())):.1f} dB')
