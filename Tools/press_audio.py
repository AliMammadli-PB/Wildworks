"""The stroke of the big press (Art/blender/bigworks.py): Art/audio/real/press_hit_000 to 002 .flac, played as its ram comes down (UGenesisSession::RunWorks).
  python3 Tools/press_audio.py        needs numpy, scipy and soundfile; then Tools/real_import.py.
Three blows cut from the CC0 recording that LoopPress is made of (docs/ASSET_LICENSES.md), each let die away before the hall behind it is heard; with it the weight of the ram and the ring of the frame,
after it the sigh of its oil, all made here."""
import numpy as np
import real_audio as R

SR = R.RATE; rng = np.random.default_rng(4)
def main():
    a = R.load(R.OUT / 'LoopPress.flac'); e = R.loudness(a, 5)
    for k, near in enumerate((.22, .90, 1.89)):
        i = int(near * 200); at = max(range(i - 12, i + 13), key=lambda j: e[j] / e[max(0, j - 6):j].mean())   # where it starts, to five milliseconds
        n = int(.95 * SR); t = np.arange(n) / SR
        b = a[at * SR // 200 - 120:][:n]; one = lambda x: x / np.abs(x).max()
        y = (one(R.band(b.copy(), 90, 1400)[:, 0]) + .42 * one(R.band(b.copy(), 1400, 8000)[:, 0])) * np.exp(-t * 7.5)   # its body before its clap: the old microphone heard them the other way round
        for hz, much, dies in ((196, .30, 9), (331, .22, 11), (522, .16, 13), (874, .09, 17)): y += much * np.sin(2 * np.pi * hz * (1 + .013 * k) * t) * np.exp(-t * dies) * np.minimum(1, t / .002)   # the plates of its frame
        deep = 62 + 34 * np.exp(-t * 30); y += .75 * np.sin(2 * np.pi * np.cumsum(deep) / SR) * np.exp(-t * 13) * np.minimum(1, t / .003)
        sigh = R.band(rng.standard_normal((n, 1)), 900, 5200)[:, 0]; sigh /= np.abs(sigh).max(); y += .10 * sigh * np.clip((t - .16) / .05, 0, 1) * np.exp(-np.maximum(0, t - .2) * 7)
        R.save(f'press_hit_{k:03d}', R.edges(R.level(y[:, None], -17, .25), .001, .2))

if __name__ == '__main__': main()
