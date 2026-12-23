"""The observatory's recorded message in English and Turkish, and in Azerbaijani: Art/genesis/StationEN.flac, StationTR.flac, StationAZ.flac. Each line starts where its subtitle appears (GenesisHUD.cpp: 0, 4.67, 8.67, 12.67 s).
  python3 Tools/station_voice.py <folder with the models> [TR AZ]      needs: pip install kokoro-onnx soundfile scipy
English: Kokoro v1.0 (Apache 2.0, github.com/thewh1teagle/kokoro-onnx releases: kokoro-v1.0.onnx, voices-v1.0.bin). The others: people_voice.py."""
import sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
from people_voice import People
models, out, RATE = Path(sys.argv[1]), Path(__file__).resolve().parents[1] / 'Art/genesis', 22050
EN = ['If you hear this, the observatory is still running.', 'The atmospheric change is unnatural.',
      'We built a system that could stop it.', 'But we ran out of time to activate Genesis.']
TR = ['Bu kaydı duyuyorsan, istasyon hâlâ çalışıyor.', 'Atmosferdeki değişim doğal değil.', 'Bunu durdurabilecek sistemi kurduk.',
      'Ama Cenesisi başlatmaya zaman kalmadı.']
AZ = ['Bu qeydi eşidirsənsə, müşahidə stansiyası hələ də işləyir.', 'Atmosferdəki dəyişiklik təbii deyil.',
      'Biz onu dayandıra biləcək sistemi qurmuşduq.', 'Amma Cenesisi işə salmağa vaxtımız çatmadı.']
START = [.25, 4.75, 8.75, 12.75]

def english():
    from kokoro_onnx import Kokoro
    k = Kokoro(str(models / 'kokoro-v1.0.onnx'), str(models / 'voices-v1.0.bin'))
    return [k.create(line, voice='am_michael', speed=.88, lang='en-us') for line in EN]

people, only = People(models), sys.argv[2:] or ['EN', 'TR', 'AZ']
def spoken(lang, lines): return [(people.speak(lang, 'Ilkin', line), 24000) for line in lines]

rng = np.random.default_rng(81)
for lang in only:
    name, lines = 'Station' + lang, english() if lang == 'EN' else spoken(lang, TR if lang == 'TR' else AZ)
    y = np.zeros(int(RATE * 16.6))
    for at, (a, rate) in zip(START, lines):
        a = resample_poly(np.asarray(a, float), RATE, rate); i = int(at * RATE)
        print(name, f'{at:.2f} s: {len(a) / RATE:.2f} s long')
        y[i:i + len(a)] += a[:len(y) - i]
    # An old recorder over a field radio: narrow, a little overdriven, with hiss, hum and a slow flutter in level.
    y = sosfilt(butter(4, [330, 3300], 'bandpass', fs=RATE, output='sos'), y)
    t = np.arange(len(y)) / RATE
    y = np.tanh(y / np.abs(y).max() * 2.1) * (.9 + .1 * np.sin(2 * np.pi * .7 * t + np.sin(3.1 * t)))
    hiss = sosfilt(butter(2, [500, 5000], 'bandpass', fs=RATE, output='sos'), rng.normal(0, 1, len(y))) * .02
    crackle = (rng.random(len(y)) > .9996) * rng.normal(0, .25, len(y))
    y = (y * .62 + hiss + sosfilt(butter(1, 3000, fs=RATE, output='sos'), crackle) + .006 * np.sin(2 * np.pi * 100 * t)) * np.minimum(1, np.minimum(t, t[-1] - t) * 8)
    sf.write(out / f'{name}.flac', np.clip(y, -1, 1), RATE, subtype='PCM_16')
