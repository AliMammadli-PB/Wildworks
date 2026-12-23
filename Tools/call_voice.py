"""Nigar on the receiver, long after: the last call (words are missing, but there is no noise over the others) and what she says when the lamp is lit. Texts from Tools/notes.json, voices and
models as in Tools/film/voice.py. Writes Art/genesis/tale/<LastCall|Lighthouse><AZ|EN|TR>.flac; then Tools/audio_import.py.
  python3 Tools/call_voice.py <folder with the models> /tmp/out [AZ TR]"""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf
sys.path.insert(0, str(Path(__file__).parent / 'film'))
from voice import RATE, speak
from people_voice import clear
ROOT = Path(__file__).resolve().parents[1]; notes = {n['id']: n for n in json.loads((ROOT / 'Tools/notes.json').read_text(encoding='utf-8'))}
for name, key, bad, most in (('LastCall', 'last_call', 1., 9.4), ('Lighthouse', 'lighthouse', .25, 11.5)):   # most: as long as the game keeps the words up (Call in GenesisNotes.cpp, GenesisSea.cpp)
    for lang in sys.argv[3:] or ('EN', 'AZ', 'TR'):
        rng = np.random.default_rng(21); text = notes[key][lang.lower()]; pieces = [p.strip() for p in text.split('...') if p.strip()]
        gap = lambda s: np.zeros(int(RATE * s)); rests = [rng.uniform(.75, 1.05) if bad == 1 else .3 for _ in pieces]; pace = .94
        while True:
            said = [speak(lang, 'NigarRadio', p, pace) for p in pieces]
            if sum(map(len, said)) / RATE + sum(rests) + 1.7 <= most or pace > 1.3: break
            pace += .04; rests = [r * .95 for r in rests]
        y = [gap(.9)]
        for a, rest in zip(said, rests): y += [a / np.sqrt((a ** 2).mean()), gap(rest)]
        y.append(gap(.8)); out = clear(np.concatenate(y))
        sf.write(ROOT / f'Art/genesis/tale/{name}{lang}.flac', out, RATE, subtype='PCM_16'); print(name, lang, round(len(out) / RATE, 2), flush=True)
