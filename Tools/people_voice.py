"""Azerbaijani and Turkish voices for every spoken line: speak(language, who, text) gives the voice at 24 kHz, without any radio over it.
clear(sound) makes any voice loud and clean: that is how all of them are heard in the game (Ali, 23 December: louder, and no radio noise).
Used by tale_voice.py, station_voice.py, call_voice.py, note_voice.py and film/voice.py. Needs: pip install onnxruntime numpy, and the program espeak-ng for the Turkish.
Both models are Kokoro-82M taught another language, both Apache 2.0. In the folder with the models:
  kokoro-az/  onnx/model.onnx, voices/*.bin   https://huggingface.co/mammadsh/kokoro-82m-az-ONNX        az_g2p.py from .../mammadsh/kokoro-82m-az
  kokoro-tr/  onnx/model.onnx, voices/*.bin, config.json, g2p_tr.py   https://huggingface.co/empiriolabsai/canora-turkish"""
import json, sys
from pathlib import Path
import numpy as np, onnxruntime as ort
import real_audio as R

RATE = 24000
# Who speaks with which voice, how fast, and how much higher than the voice is. The Turkish model has one man and one woman.
CAST = {
    'AZ': {'Ilkin': ('am_elchin', .92), 'Rauf': ('am_tural', 1.02), 'Sevda': ('af_nigar', .92), 'Nigar': ('af_aynur', 1.)},
    'TR': {'Ilkin': ('emre', .92), 'Rauf': ('emre', 1.08, 1.08), 'Sevda': ('elif', 1.02), 'Nigar': ('elif', 1.08)},
}


def clear(a, loud=-18.5):
    """A voice at 24 kHz without rumble or a breath of the model's own noise in its pauses, its quiet words lifted, all of it `loud` dB as the ear hears it
    (about -14 LUFS), the highest peak at -1 dB."""
    f = np.fft.rfft(a); q = np.fft.rfftfreq(len(a), 1 / RATE); a = np.fft.irfft(f / np.sqrt(1 + (80 / np.maximum(q, 1e-3)) ** 8), len(a))
    n = RATE // 100; k = len(a) // n + 1; e = np.sqrt((np.pad(a, (0, k * n - len(a))).reshape(k, n) ** 2).mean(1)); top = np.percentile(e[e > .02 * e.max()], 90)
    db = 20 * np.log10(np.maximum(e, 1e-7) / top)
    held = np.lib.stride_tricks.sliding_window_view(np.pad(db, (6, 12), 'edge'), 19).max(1)   # a word's soft start and end stay open
    gain = np.where(held > -30, np.minimum(9, np.maximum(0, -6 - held) * .5) - np.maximum(0, held) * .5, -3 * (-30 - np.maximum(held, -50)))
    w = np.hanning(9)[1:-1]; gain = np.convolve(np.pad(gain, 3, 'edge'), w / w.sum(), 'valid')
    a = a * 10 ** (np.interp(np.arange(len(a)), (np.arange(k) + .5) * n, gain) / 20)
    for _ in range(3):   # turning the peaks down makes it quieter: once more
        wide = np.interp(np.arange(0, len(a), RATE / R.RATE), np.arange(len(a)), a)[:, None]
        a = R.level(a[:, None], 20 * np.log10(np.sqrt((a ** 2).mean())) + loud - R.heard(wide))[:, 0]
    f = np.fft.rfft(a); between = np.fft.irfft(f, 4 * len(a)) * 4   # peaks between the samples count too
    return a * min(1, 10 ** (-1 / 20) / np.abs(between).max())


class People:
    def __init__(self, models):
        self.at, self.have = Path(models), {}

    def model(self, lang):
        if lang not in self.have:
            d = self.at / f'kokoro-{lang.lower()}'; sys.path.insert(0, str(d))
            if lang == 'AZ':
                import az_g2p; sounds, ids = lambda t: [ipa for _, ipa in az_g2p.chunk_az_text(t)], az_g2p.KOKORO_VOCAB
            else:
                import g2p_tr; g = g2p_tr.TurkishG2P(); sounds, ids = lambda t: [g(t)[0]], json.loads((d / 'config.json').read_text(encoding='utf-8'))['vocab']
            self.have[lang] = sounds, ids, ort.InferenceSession(str(d / 'onnx/model.onnx'), providers=['CPUExecutionProvider']), d / 'voices'
        return self.have[lang]

    def speak(self, lang, who, text, pace=1.):
        sounds, ids, net, voices = self.model(lang); voice, speed, up = (*CAST[lang][who], 1.)[:3]
        style = np.fromfile(voices / f'{voice}.bin', np.float32).reshape(-1, 1, 256); out = []
        for ipa in sounds(text):
            n = [ids[p] for p in ipa if p in ids]
            out.append(net.run(None, {'input_ids': np.array([[0, *n, 0]], np.int64), 'style': style[min(len(n), len(style)) - 1], 'speed': np.array([speed * pace / up], np.float32)})[0].ravel())
        a = np.concatenate(out).astype(float)
        if up != 1: a = np.interp(np.arange(0, len(a) - 1, up), np.arange(len(a)), a)   # played faster: higher, from a smaller throat
        loud = np.flatnonzero(np.abs(a) > .02 * np.abs(a).max())
        return a[max(0, loud[0] - 240):loud[-1] + 720]   # the first consonant and the last breath are quieter than that
