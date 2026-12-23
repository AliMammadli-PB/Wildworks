"""Nigar on the receiver, long after: the last call (broken by noise) and what she says when the lamp is lit. Texts from Tools/notes.json, voices and
models as in Tools/film/voice.py. Writes Art/genesis/tale/<LastCall|Lighthouse><AZ|EN|TR>.flac; then Tools/audio_import.py.
  python3 Tools/call_voice.py <folder with the models> /tmp/out [AZ TR]"""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
sys.path.insert(0, str(Path(__file__).parent / 'film'))
from voice import RATE, speak, through
ROOT = Path(__file__).resolve().parents[1]; notes = {n['id']: n for n in json.loads((ROOT / 'Tools/notes.json').read_text(encoding='utf-8'))}
band = lambda x, lo, hi: sosfilt(butter(3, [lo, hi], 'bandpass', fs=RATE, output='sos'), x)
for name, key, bad, most in (('LastCall', 'last_call', 1., 9.4), ('Lighthouse', 'lighthouse', .25, 11.5)):   # most: as long as the game keeps the words up (Call in GenesisNotes.cpp, GenesisSea.cpp)
    for lang in sys.argv[3:] or ('EN', 'AZ', 'TR'):
        rng = np.random.default_rng(21); text = notes[key][lang.lower()]; pieces = [p.strip() for p in text.split('...') if p.strip()]
        gap = lambda s: np.zeros(int(RATE * s)); rests = [rng.uniform(.75, 1.05) if bad == 1 else .3 for _ in pieces]; pace = .94
        while True:
            said = [through(speak(lang, 'NigarRadio', p, pace), 'NigarRadio', False) for p in pieces]
            if sum(map(len, said)) / RATE + sum(rests) + 1.7 <= most or pace > 1.3: break
            pace += .04; rests = [r * .95 for r in rests]
        y, holes = [gap(.9)], []
        for a, rest in zip(said, rests): y.append(a); holes.append(sum(map(len, y)) / RATE); y.append(gap(rest))
        y.append(gap(.8)); y = np.concatenate(y); t = np.arange(len(y)) / RATE
        hiss = band(rng.normal(0, 1, len(y)), 400, 5200); hiss /= hiss.std(); crackle = band((rng.random(len(y)) < 26 / RATE) * rng.normal(0, 1, len(y)), 700, 6000); crackle /= np.abs(crackle).max()
        swell = np.full(len(y), .35)
        for h in holes: swell += bad * .9 * np.exp(-((t - h - .35) / .34) ** 2)   # the noise rises where the words are lost
        fade = 1 - bad * .55 * np.clip(np.interp(t, np.arange(0, t[-1] + 1, .23), np.convolve(rng.normal(0, .6, len(np.arange(0, t[-1] + 1, .23))), [.25, .5, .25], 'same')), 0, 1)
        whistle = np.sin(2 * np.pi * np.cumsum(1350 + 380 * np.sin(2 * np.pi * .13 * t + 1)) / RATE) * .012 * bad
        out = y * fade * .9 + hiss * swell * .045 + crackle * .16 * (.4 + .6 * bad) + whistle * swell
        out *= np.minimum(1, np.minimum(t, t[-1] - t) * 6)
        out *= .8 / np.abs(out).max(); sf.write(ROOT / f'Art/genesis/tale/{name}{lang}.flac', out, RATE, subtype='PCM_16'); print(name, lang, round(len(out) / RATE, 2), flush=True)
