"""The engineer's radio messages of Tools/tales.json: their voices in English, Azerbaijani and Turkish (Art/genesis/tale/Tale<EN|AZ|TR><n>.flac)
and the table the game reads (Source/Wildworks/GenesisTales.inl), with how long the slot of a line in each message is.
  python3 Tools/tale_voice.py <folder with the models> [first number to make; those before it keep their files and lines]       needs: pip install kokoro-onnx piper-tts soundfile scipy
The models are the ones of station_voice.py, both free to use. No free Azerbaijani voice exists: the Turkish one speaks it, from
Azerbaijani sounds (espeak's), with the few it was never taught given the nearest one it knows. Then run Tools/audio_import.py."""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
from kokoro_onnx import Kokoro
from piper import PiperVoice, SynthesisConfig
from piper.phonemize_espeak import EspeakPhonemizer
root, models, RATE = Path(__file__).resolve().parents[1], Path(sys.argv[1]), 22050
out = root / 'Art/genesis/tale'; out.mkdir(parents=True, exist_ok=True)
tales = json.load(open(root / 'Tools/tales.json', encoding='utf-8'))
kokoro = Kokoro(str(models / 'kokoro-v1.0.onnx'), str(models / 'voices-v1.0.bin'))
piper = PiperVoice.load(str(models / 'vits-piper-tr_TR-fahrettin-medium/tr_TR-fahrettin-medium.onnx'))
# The notes left in the valley ("who": Sevda) are another voice. Every free Turkish woman's voice forbids commercial use, so hers is
# the same recordings spoken slowly and played back faster by HER: higher, and from a smaller throat.
HER = 1.45
start = int(sys.argv[2]) if len(sys.argv) > 2 else 0
phonemizer = EspeakPhonemizer()
NEAR = {'x': 'h', 'c': 'k', 'ə': 'ɯ', 'ˌ': '', '\u0327': ''}  # what Turkish has no sound for

def speak(lang, text, she=False):
    if lang == 'en': a, rate = kokoro.create(text.replace('Ilkin', 'Ilkeen').replace('Rahimov', 'Rahheemov'), voice='af_kore' if she else 'am_michael', speed=.9, lang='en-us')
    else:
        slow = SynthesisConfig(length_scale=1.1 * (HER if she else 1))
        if lang == 'tr': parts = [c.audio_float_array for c in piper.synthesize(text, slow)]
        else:
            parts = []
            for sentence in phonemizer.phonemize('az', text):
                known = [p for p in (NEAR.get(p, p) for p in sentence) if p]
                parts.append(piper.phoneme_ids_to_audio(piper.phonemes_to_ids(known), slow))
        a, rate = np.concatenate([np.concatenate([p, np.zeros(4000)]) for p in parts]), int(piper.config.sample_rate * (HER if she else 1))
    a = np.asarray(a, float).ravel()
    loud = np.flatnonzero(np.abs(a) > .02 * np.abs(a).max())
    return resample_poly(a[loud[0]:loud[-1] + 1], RATE, rate)

rng, table = np.random.default_rng(5 + start), (root / 'Source/Wildworks/GenesisTales.inl').read_text(encoding='utf-8').split('\n')[1:start + 1]
table = [line.rstrip(',') for line in table]
for n, tale in list(enumerate(tales))[start:]:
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
(root / 'Source/Wildworks/GenesisTales.inl').write_text('// Written by Tools/tale_voice.py from Tools/tales.json. Names and lines: English, Azerbaijani, Turkish.\n' + ',\n'.join(table) + '\n', encoding='utf-8')
