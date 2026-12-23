"""The engineer's radio messages of Tools/tales.json: their voices in English, Azerbaijani and Turkish (Art/genesis/tale/Tale<EN|AZ|TR><n>.flac)
and the table the game reads (Source/Wildworks/GenesisTales.inl), with how long the slot of a line in each message is.
  python3 Tools/tale_voice.py <folder with the models> [first number to make; those before it keep their files and lines]       needs: pip install kokoro-onnx soundfile scipy
  python3 Tools/tale_voice.py <folder with the models> keep       Azerbaijani and Turkish again, each line spoken fast enough for the slot it has: the table and the English stay
English is Kokoro v1.0 (Apache 2.0, see station_voice.py); Azerbaijani and Turkish are people_voice.py's. Then run Tools/audio_import.py."""
import json, re, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
from people_voice import People
root, models, RATE = Path(__file__).resolve().parents[1], Path(sys.argv[1]), 22050
out = root / 'Art/genesis/tale'; out.mkdir(parents=True, exist_ok=True)
tales = json.load(open(root / 'Tools/tales.json', encoding='utf-8'))
people, keep = People(models), sys.argv[2:] == ['keep']
if not keep:
    from kokoro_onnx import Kokoro
    kokoro = Kokoro(str(models / 'kokoro-v1.0.onnx'), str(models / 'voices-v1.0.bin'))
start = int(sys.argv[2]) if len(sys.argv) > 2 and not keep else 0

def speak(lang, text, she=False, pace=1.):
    if lang == 'en': a, rate = kokoro.create(text.replace('Ilkin', 'Ilkeen').replace('Rahimov', 'Rahheemov'), voice='af_kore' if she else 'am_michael', speed=.9, lang='en-us')
    else: a, rate = people.speak(lang.upper(), 'Sevda' if she else 'Ilkin', text, pace), 24000
    a = np.asarray(a, float).ravel()
    loud = np.flatnonzero(np.abs(a) > .02 * np.abs(a).max())
    return resample_poly(a[loud[0]:loud[-1] + 1], RATE, rate)

def fit(lang, text, she, most):   # a little faster where a line is too long for its slot
    pace, a = 1., speak(lang, text, she)
    while len(a) / RATE > most and pace < 1.3: pace += .04; a = speak(lang, text, she, pace)
    if len(a) / RATE > most: print('TOO LONG', lang, round(len(a) / RATE, 2), 'of', most, text)
    return a

old = (root / 'Source/Wildworks/GenesisTales.inl').read_text(encoding='utf-8').split('\n')[1:]
rng, table = np.random.default_rng(5 + start), old[:start]
table = [line.rstrip(',') for line in table]
for n, tale in list(enumerate(tales))[start:]:
    if keep:
        slot = float(re.search(r'([\d.]+)f}', old[n])[1])
        said = {lang: [fit(lang, line, 'who' in tale, slot - .3) for line in tale[lang]] for lang in ('az', 'tr')}
    else:
        said = {lang: [speak(lang, line, 'who' in tale) for line in tale[lang]] for lang in ('en', 'az', 'tr')}
        slot = round(max(len(a) for lines in said.values() for a in lines) / RATE + .75, 1)
    for lang, lines in said.items():
        y = np.zeros(int(RATE * slot * 3))
        for i, a in enumerate(lines):
            at = int((slot * i + .3) * RATE); y[at:at + len(a)] += a / np.abs(a).max()
        # A field radio: narrow, a little overdriven, with hiss, and a click of the switch at both ends.
        y = sosfilt(butter(4, [300, 3600], 'bandpass', fs=RATE, output='sos'), y)
        t = np.arange(len(y)) / RATE
        y = np.tanh(y / np.abs(y).max() * 1.8) * (.94 + .06 * np.sin(2 * np.pi * .6 * t))
        y = y * .66 + sosfilt(butter(2, [500, 5000], 'bandpass', fs=RATE, output='sos'), rng.normal(0, 1, len(y))) * .014
        for at in (.03, slot * 3 - .12):
            i = int(at * RATE); m = int(.03 * RATE); y[i:i + m] += rng.normal(0, .3, m) * np.exp(-np.arange(m) / 90)
        sf.write(out / f'Tale{lang.upper()}{n}.flac', np.clip(y * np.minimum(1, np.minimum(t, t[-1] - t) * 40), -1, 1), RATE, subtype='PCM_16')
    q = lambda v: '{' + ','.join('TEXT("%s")' % s for s in v) + '}'
    table.append('\t\t{%s,{%s},%.1ff}' % (q(tale['name']), ','.join(q(tale[l]) for l in ('en', 'az', 'tr')), slot))
    print(n, slot, {k: [round(len(a) / RATE, 1) for a in v] for k, v in said.items()}, flush=True)
if not keep: (root / 'Source/Wildworks/GenesisTales.inl').write_text('// Written by Tools/tale_voice.py from Tools/tales.json. Names and lines: English, Azerbaijani, Turkish.\n' + ',\n'.join(table) + '\n', encoding='utf-8')
