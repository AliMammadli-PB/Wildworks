"""The spoken lines of the opening film in English, Azerbaijani and Turkish, and where each begins.
  python3 Tools/film/voice.py <folder with the models> <out>      needs: pip install kokoro-onnx soundfile scipy
(cut.py knows best when each begins.) Writes <out>/line<n><EN|AZ|TR>.flac and <out>/lines.json: {language: [[line, begins in the full film, begins in the short one or null, seconds], ...]}.
English: Kokoro v1.0. Azerbaijani and Turkish: Tools/people_voice.py."""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from people_voice import People
models, out, RATE = Path(sys.argv[1]), Path(sys.argv[2]), 24000; out.mkdir(parents=True, exist_ok=True)
FULL = {1: 4, 2: 4, 3: 5, 4: 6, 5: 4, 6: 2.5, 7: 2, 8: 3.5, 9: 3.5, 10: 5.5, 11: 4, 12: 4.5, 13: 4, 14: 7, 15: 4, 16: 2, 17: 4, 18: 6}
SHORT = {1: 3, 3: 4, 4: 6, 5: 4, 7: 2, 8: 3, 10: 5, 11: 1.5, 13: 3, 14: 6, 15: 3, 18: 5}
# line: who, the shot it begins in, seconds into it, the longest it may take, and its text
LINES = {
 1: ('Ilkin', 1, .35, 5.6, 'This is the observatory. If anyone hears this, we are still here.', 'Bura müşahidə stansiyasıdır. Kimsə eşidirsə, biz hələ buradayıq.', 'Burası gözlem istasyonu. Duyan varsa, biz hâlâ buradayız.'),
 2: ('Rauf', 3, 3.6, 5.4, 'Every evening, the same voice. And the chart shows nothing but water.', 'Hər axşam eyni səs. Xəritədə isə sudan başqa heç nə yoxdur.', 'Her akşam aynı ses. Haritada ise sudan başka bir şey yok.'),
 3: ('Nigar', 4, 4.4, 1.5, 'There is your water.', 'Budur sənin suyun.', 'İşte senin suyun.'),
 4: ('Rauf', 5, .1, 2.6, 'Nigar, these were packed nineteen years ago.', 'Nigar, bunlar on doqquz il əvvəl yığılıb.', 'Nigar, bunlar on dokuz yıl önce katlanmış.'),
 5: ('Nigar', 5, 2.75, 2.2, 'Then we had better not need them.', 'Onda dua et ki, lazım olmasın.', 'O zaman dua et, lazım olmasın.'),
 6: ('Nigar', 8, 1.1, 2.6, 'Engine is gone. Get out. Now!', 'Mühərrik getdi. Tullanın. İndi!', 'Motor gitti. Atlayın. Hemen!'),
 7: ('Rauf', 10, .5, 2.7, 'Follow the voice! We meet there!', 'Səsin dalınca gedin! Orada görüşərik!', 'Sesin peşinden gidin! Orada buluşuruz!'),
 8: ('NigarRadio', 18, 1.7, 5.2, 'I am down... east of you, I think. Rauf went north. Can you...', 'Mən yerdəyəm... deyəsən, səndən şərqdə. Rauf şimala düşdü. Sən...', 'Yerdeyim... sanırım senin doğunda. Rauf kuzeye düştü. Sen...')}
people, kokoro = People(models), None
ENGLISH = {'Ilkin': ('am_michael', .9), 'Rauf': ('bm_george', 1.05), 'Nigar': ('af_heart', 1.05)}
def speak(lang, who, text, pace=1.):
    global kokoro
    who = who.replace('Radio', '')
    if lang == 'EN':
        if not kokoro:
            from kokoro_onnx import Kokoro
            kokoro = Kokoro(str(models / 'kokoro-v1.0.onnx'), str(models / 'voices-v1.0.bin'))
        v, s = ENGLISH[who]; a, rate = kokoro.create(text, voice=v, speed=s * pace, lang='en-gb' if v[0] == 'b' else 'en-us')
    else: a, rate = people.speak(lang, who, text, pace), 24000
    a = np.asarray(a, float).ravel(); loud = np.flatnonzero(np.abs(a) > .02 * np.abs(a).max()); return resample_poly(a[loud[0]:loud[-1] + 1], RATE, rate)
def through(a, who, shout):   # Ilkin and line 8 through the little receiver, the friends through headsets, a shout through the wind
    b = lambda lo, hi, o=3: butter(o, [lo, hi], 'bandpass', fs=RATE, output='sos'); a = a / np.abs(a).max()
    if who in ('Ilkin', 'NigarRadio'): a = np.tanh(sosfilt(b(320, 3500, 4), a) * 2.4)
    elif shout: a = np.tanh(sosfilt(b(180, 8000), a) * 1.9)
    else: a = np.tanh(sosfilt(b(240, 5200), a) * 1.5)
    return .8 * a / np.abs(a).max()
if __name__ == '__main__':
    starts = lambda table, n: sum(s for k, s in table.items() if k < n); found = {}
    for i, lang in enumerate(('EN', 'AZ', 'TR')):
        found[lang] = []
        for n, (who, shot, at, most, *text) in LINES.items():
            a = speak(lang, who, text[i]); long = len(a) / RATE
            if long > most: a = speak(lang, who, text[i], min(1.35, long / most * 1.02))
            a = through(a, who, n in (6, 7)); sf.write(out / f'line{n}{lang}.flac', a, RATE, subtype='PCM_16')
            short = starts(SHORT, 4) - .4 if n == 2 else starts(SHORT, shot) + min(at, SHORT[shot] * at / FULL[shot]); found[lang].append([n, round(starts(FULL, shot) + at, 2), round(short, 2), round(len(a) / RATE, 2)])
            print(lang, n, 'long', round(long, 2), '->', round(len(a) / RATE, 2), 'of', most, flush=True)
    (out / 'lines.json').write_text(json.dumps(found, indent=1))
