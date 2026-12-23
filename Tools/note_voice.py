"""The pages found on the island, read by who wrote them: Art/genesis/tale/Note_<id><EN|AZ|TR>.flac; then Tools/audio_import.py.
As clean and as loud as the messages. Texts from Tools/notes.json; the letters they are signed with are not read.
  python3 Tools/note_voice.py <folder with the models>      needs: pip install kokoro-onnx soundfile scipy, models as in film/voice.py"""
import json, re, sys
from pathlib import Path
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
from people_voice import People, RATE, clear
models, root = Path(sys.argv[1]), Path(__file__).resolve().parents[1]
ENGLISH = {'Ilkin': ('am_michael', .9), 'Rauf': ('bm_george', 1.), 'Nigar': ('af_heart', 1.)}   # as in film/voice.py
people, kokoro = People(models), Kokoro(str(models / 'kokoro-v1.0.onnx'), str(models / 'voices-v1.0.bin'))
gap = lambda s: np.zeros(int(RATE * s))

def said(lang, who, text):
    if lang != 'EN': return people.speak(lang, who, text, .96)
    voice, speed = ENGLISH[who]
    return np.asarray(kokoro.create(text.replace('Tofig', 'Tofeeg'), voice=voice, speed=speed, lang='en-gb' if voice[0] == 'b' else 'en-us')[0], float).ravel()

for note in json.loads((root / 'Tools/notes.json').read_text(encoding='utf-8')):
    if note['kind'].startswith('voice') or note['id'] == 'filter_key': continue   # spoken on the receiver: call_voice.py; the unsigned page stays silent, or its voice would name the writer
    for lang in ('EN', 'AZ', 'TR'):
        y = [gap(.25)]
        for part in note[lang.lower()].split(' / '):
            signed = re.search(r' ([NR])\.$', part); who = {'N': 'Nigar', 'R': 'Rauf'}[signed[1]] if signed else 'Ilkin'
            a = said(lang, who, part[:signed.start()] if signed else part); y += [a / np.sqrt((a ** 2).mean()), gap(.6)]
        y = clear(np.concatenate(y))
        sf.write(root / f'Art/genesis/tale/Note_{note["id"]}{lang}.flac', y, RATE, subtype='PCM_16')
        print(note['id'], lang, who, round(len(y) / RATE, 1), 's, peak', round(np.abs(y).max(), 2), flush=True)
