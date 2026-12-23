"""The player's cries when hurt, and the breath a stag blows out before it charges.
The cries are three recorded human voices from Freedoom and Blasphemer (BSD, docs/ASSET_LICENSES.md), old 8 bit sounds: this
takes the hiss out, gives them back the air above what they were cut off at, and makes two of each, a little apart in pitch.
hurt_000 to 002 are for a knock, 003 to 005 for a heavy blow. A snort is nothing but air, so that one is made here.
python3 Tools/voice_audio.py   (numpy, scipy, soundfile) writes Art/audio/real; Tools/real_import.py brings them in."""
import os
import numpy as np, soundfile as sf
from scipy import signal
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Art', 'audio')
SRC, OUT, R = os.path.join(HERE, 'src', 'voice'), os.path.join(HERE, 'real'), 48000
rnd = np.random.default_rng(5)

def band(x, lo=None, hi=None, order=4):
    if lo and hi: s = signal.butter(order, (lo, hi), 'bandpass', fs=R, output='sos')
    else: s = signal.butter(order, lo or hi, 'highpass' if lo else 'lowpass', fs=R, output='sos')
    return signal.sosfiltfilt(s, x)

def clean(x):
    """Each frequency is let through as far as it stands over the hiss of the quietest tenth of the recording."""
    f, t, s = signal.stft(x, R, nperseg=1024, noverlap=768)
    m = np.abs(s); floor = np.quantile(m, .1, axis=1, keepdims=True) * 2.5 + 1e-5
    g = np.clip(1 - (floor / (m + 1e-9)) ** 2, .02, 1)
    g = signal.medfilt2d(g, (3, 3))
    return signal.istft(s * g, R, nperseg=1024, noverlap=768)[1]

def cry(name, pitch, length, loud):
    x, r = sf.read(os.path.join(SRC, name + '.flac'))
    x = signal.resample_poly(x - x.mean(), int(R / pitch), r)          # a smaller chest or a larger one, slightly
    x = clean(x)
    top = r / 2 * pitch * .9
    env = band(np.abs(x), hi=40)
    env = np.clip(env, 0, None) / (np.abs(env).max() + 1e-9)
    air = band(rnd.standard_normal(len(x)), lo=min(top, 8000) * .8, hi=11000 if top > 5000 else 9000, order=2)
    x = x / np.abs(x).max() + air / np.abs(air).max() * env ** 1.4 * (.05 if top > 8000 else .09)
    x = band(x, lo=95, order=2)
    live = np.flatnonzero(np.abs(x) > .02); x = x[max(0, live[0] - 200):live[-1] + 2400]
    n = min(len(x), int(length * R)); x = x[:n]
    x[:120] *= np.linspace(0, 1, 120); k = min(n // 2, int(.12 * R)); x[-k:] *= np.cos(np.linspace(0, np.pi / 2, k)) ** 2
    x = np.tanh(x / np.abs(x).max() * 1.4)
    return x * 10 ** ((loud - 20 * np.log10(np.sqrt((x ** 2).mean()))) / 20)

def snort(length, low):
    """Air through two nostrils: a hard start, the flutter of the soft parts, and the two hollows of the nose."""
    n = int(length * R); t = np.arange(n) / R
    air = rnd.standard_normal(n)
    x = sum(g * signal.sosfilt(signal.butter(2, (f * .75, f * 1.3), 'bandpass', fs=R, output='sos'), air) for f, g in ((low, 1.), (low * 2.6, .7), (low * 6, .28)))
    env = np.minimum(t / .012, 1) * np.exp(-((t / length) ** 1.6) * 3.4)
    flutter = 1 - .55 * (.5 + .5 * signal.sawtooth(2 * np.pi * np.cumsum(34 - 9 * t / length + rnd.normal(0, 1.5)) / R, .3))
    x = x * env * flutter
    x[-900:] *= np.linspace(1, 0, 900)
    return x / np.abs(x).max() * .7

if __name__ == '__main__':
    made = [cry('plroof', 1.0, .45, -17), cry('plroof', .92, .5, -17), cry('plrpai', 1.05, .45, -16),
            cry('dsplpain', .84, .7, -14), cry('dsplpain', .77, .75, -14), cry('dsplpain', .9, .62, -14)]
    for n, x in enumerate(made): sf.write(os.path.join(OUT, f'hurt_{n:03d}.flac'), np.clip(x, -.98, .98), R, subtype='PCM_16')
    for n, (l, f) in enumerate(((.55, 520), (.42, 600), (.7, 470))): sf.write(os.path.join(OUT, f'stag_snort_{n:03d}.flac'), snort(l, f), R, subtype='PCM_16')
    for f in sorted(os.listdir(OUT)):
        if f.startswith(('hurt_', 'stag_')):
            x, _ = sf.read(os.path.join(OUT, f)); print(f, f'{len(x) / R:.2f} s, peak {np.abs(x).max():.2f}, {20 * np.log10(np.sqrt((x ** 2).mean())):.1f} dB')
