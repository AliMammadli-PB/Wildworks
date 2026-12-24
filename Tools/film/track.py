"""The sound of the film: python Tools/film/track.py <folder with the recorded lines> <out.flac> [--shots m09 | m01,m02,...] [--bare]
Own recordings and free ones of Art/film/sound and Art/audio/real; every sound is set on the clock of its shot, so a shot can be cut out or moved with its sound."""
import argparse, subprocess, numpy as np
from pathlib import Path
R = 48000; ROOT = Path(__file__).resolve().parents[2]; HOME = [ROOT / 'Art/film/sound', ROOT / 'Art/audio/real', ROOT / 'Art/audio', ROOT / 'Art/genesis/camp']; rng = np.random.default_rng(9)
SECS = dict(m01=5., m02=4., m03=4., m04=4.6, m05=4.6, m06=4.6, m07=5., m08=2.2, m09=4., m10=3.9, m11=3.8, m12=5., m13=5., m14=1.6, m15=7., m16=6., m17=5.)
def read(name, how='', words=None):
    p = Path(words) / f'{name}_AZ.flac' if words else next((q for h in HOME for x in ('.flac', '.wav') for q in h.rglob(name + x)), None)
    if p is None or not p.exists(): raise SystemExit('no sound ' + name)
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), *(['-af', how] if how else []), '-f', 'f32le', '-ac', '2', '-ar', str(R), '-'], capture_output=True).stdout, 'f4').reshape(-1, 2).copy()
def loop(x, n, seam=.5):
    k = min(int(seam * R), len(x) // 3); w = np.linspace(0, 1, k)[:, None]; y = x.copy()
    while len(y) < n: y = np.concatenate([y[:-k], y[-k:] * np.sqrt(1 - w) + x[:k] * np.sqrt(w), x[k:]])
    return y[:n]
class Track:
    def __init__(s, plan):
        s.at = {}; t = 0.
        for k in plan: s.at[k] = t; t += SECS[k]
        s.n = int(t * R); s.a = np.zeros((s.n, 2)); s.v = np.zeros((s.n, 2)); s.k = None
    def shot(s, k): s.k = k if k in s.at else None; return s.k is not None
    def bed(s, name, db, a=0., b=None, up=.25, down=.25, how='', skip=0., curve=None):
        """A lasting sound from second a to b of the shot, by its loudness; b beyond the end of the shot runs into the next one."""
        t0 = s.at[s.k]; b = SECS[s.k] if b is None else b; i, j = int((t0 + a) * R), int((t0 + b) * R); y = loop(read(name, how)[int(skip * R):], j - i).astype('f8'); y *= 10 ** (db / 20) / (np.sqrt((y ** 2).mean()) + 1e-9); m = len(y); T = np.arange(m) / R
        w = np.clip(T / max(up, 1e-3), 0, 1) * np.clip((m / R - T) / max(down, 1e-3), 0, 1); w = np.sin(w * np.pi / 2)
        if curve: w = w * np.interp(T + a, *zip(*curve))
        s.put(s.a, y * w[:, None], i)
    def hit(s, name, db, at, how='', skip=0., sec=None, pan=0.):
        """One sound, by its peak."""
        y = read(name, how)[int(skip * R):]; y = y[:int(sec * R)] if sec else y; y = y / (np.abs(y).max() + 1e-9) * 10 ** (db / 20); e = min(int(.05 * R), len(y) // 4); y[-e:] *= np.linspace(1, 0, e)[:, None]; y = y * np.array([1 - max(0, pan), 1 + min(0, pan)]); s.put(s.a, y, int((s.at[s.k] + at) * R))
    def boom(s, db, at, f=46., sec=.9):
        t = np.arange(int(sec * R)) / R; y = np.sin(2 * np.pi * (f * t + 14 * np.exp(-t * 9) / 9 * -1)) * np.exp(-t * 5.5) * np.clip(t * 120, 0, 1); s.put(s.a, np.repeat((y / np.abs(y).max() * 10 ** (db / 20))[:, None], 2, 1), int((s.at[s.k] + at) * R))
    def lay(s, y, db, at): s.put(s.a, y / (np.abs(y).max() + 1e-9) * 10 ** (db / 20), int((s.at[s.k] + at) * R))
    def beep(s, db, a, b, every=.92, f=880.):
        t = np.arange(int(.20 * R)) / R; y = (np.sin(2 * np.pi * f * t) + .35 * np.sin(2 * np.pi * 2 * f * t)) * np.clip(t * 200, 0, 1) * np.clip((.20 - t) * 60, 0, 1) * 10 ** (db / 20) * .7
        while a < b: s.put(s.a, np.stack([y, y * .8], 1), int((s.at[s.k] + a) * R)); a += every
    def say(s, line, at, db=-3., how=''): y = read(line, how, A.words); y = y[:, :1].repeat(2, 1); s.put(s.v, y / (np.abs(y).max() + 1e-9) * 10 ** (db / 20), int((s.at[s.k] + at) * R))
    def put(s, to, y, i):
        if i < 0: y = y[-i:]; i = 0
        y = y[:max(0, s.n - i)]; to[i:i + len(y)] += y
    def music(s, path, db=-25.):
        """The score of score.py; each shot takes its own piece of it."""
        x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(R), '-'], capture_output=True).stdout, 'f4').reshape(-1, 2).astype('f8'); x *= 10 ** (db / 20) / np.sqrt((x ** 2).mean()); t = 0.
        for k, d in SECS.items():
            if k in s.at: s.put(s.a, x[int(t * R):int((t + d) * R)], int(s.at[k] * R))
            t += d
    def save(s, out):
        k = int(.12 * R); v = np.abs(s.v).max(1); c = np.concatenate([[0.], np.cumsum(v ** 2)]); i = np.arange(s.n); e = np.sqrt((c[np.minimum(i + k, s.n)] - c[np.maximum(i - k, 0)]) / (2 * k)); duck = 1 - .62 * np.clip(e / .04, 0, 1)   # the world steps back a little under a voice
        y = s.a * duck[:, None] + s.v; p = np.abs(y).max(); y = np.tanh(y * 1.05) if p > .9 else y; y *= min(1., .89 / np.abs(y).max()); e = int(.02 * R); y[:e] *= np.linspace(0, 1, e)[:, None]; y[-e:] *= np.linspace(1, 0, e)[:, None]
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ac', '2', '-ar', str(R), '-i', '-', '-c:a', 'flac', '-sample_fmt', 's16', str(out)], input=y.astype('f4').tobytes(), check=True); print(out, round(s.n / R, 2), 's, peak before', round(float(p), 2))
def ring(f0=3100., sec=.5, seed=1):   # a key on its ring: a few high tones that do not fit together
    g = np.random.default_rng(seed); t = np.arange(int(sec * R)) / R; y = sum(a * np.sin(2 * np.pi * f0 * m * t + g.uniform(0, 6)) * np.exp(-t * d) for m, a, d in ((1, 1, 16), (1.47, .7, 22), (2.09, .5, 30), (2.56, .35, 38))); return np.stack([y, y * .8], 1)
def score(T):
    if T.shot('m01'):   # the iron touches the board at .2 and again after 2.6 s, the radio answers
        T.bed('forest_morning', -33, 0, 17.8, .8, .9, 'lowpass=f=2200'); T.bed('wind_winter', -36, 0, 17.8, .8, .9, 'lowpass=f=500'); T.hit('click_001', -26, .25); T.hit('radio_tuning_000', -24, .9, 'highpass=f=400,lowpass=f=3200', sec=1.5); T.hit('click_002', -28, 2.6); T.hit('radio_shortwave', -25, 3.3, 'highpass=f=400,lowpass=f=3000', 2., 1.9)
    if T.shot('m02'):   # he comes up at .0 to 1.1 s
        T.hit('metal_blow_001', -25, .12, 'highpass=f=300,lowpass=f=4000')
        for i in range(5): T.hit(f'click_00{i % 4}', -27 - i % 2 * 3, .30 + .085 * i)
        T.hit('metal_blow_003', -30, 1.62, 'highpass=f=500'); T.hit('webbing_creak_002', -36, 2.2, sec=.8)
    if T.shot('m03'):
        for i, (t, d) in enumerate(((.28, -26), (.52, -29), (.80, -31), (1.10, -34), (1.55, -37), (2.42, -27), (2.66, -30), (2.95, -34))): T.lay(ring(2900 + 170 * (i % 3), seed=i), d, t)
    if T.shot('m04'):
        T.hit('cloth_flap', -36, .2, 'highpass=f=900,lowpass=f=5000', 3., 2.4)
        for t in (3.25, 3.60): T.hit('body_fall_001', -26, t, 'lowpass=f=420', sec=.35)
        T.bed('plane_outside', -30, 3.4, 4.6, 1.2, .02, 'lowpass=f=1500')
    if T.shot('m05'): T.bed('plane_outside', -23, -.05, 4.7, .15, .25, curve=((0, .8), (2.3, 1.25), (4.6, .8))); T.bed('wind_canopy', -34, 0, 4.6)
    if T.shot('m06'): T.bed('plane_outside', -24, -.10, 4.7, .3, .3, 'lowpass=f=2600', 6.); T.bed('wind_winter', -29, 0, 4.6, .3, .3)
    if T.shot('m07'):   # quiet; at 2.75 s something is out there
        T.bed('plane_cabin', -25, -.10, 5.0, .2, .05); T.bed('cabin_rattle_001', -36, 0, 5.); T.hit('geese_near', -27, 2.55, 'lowpass=f=2200', .5, 2.45)
    if T.shot('m08'):   # the flock comes at us, the last one into the propeller
        T.bed('plane_outside', -23, -.05, 2.2, .05, .01, skip=3.); T.hit('geese_near', -16, -.1, skip=2., sec=2.3); T.hit('wing_beats_000', -15, .15, sec=1.9); T.hit('wing_beats_001', -13, .75, sec=1.4); T.hit('metal_blow_001', -7, 2.02); T.hit('glass_crack_001', -12, 2.06); T.boom(-7, 2.04, 52); A.bare or T.say('F09', .12, -3, 'highpass=f=120')
    if T.shot('m09'):   # jolts of the picture at .30, 1.50 and 2.70 s, the look at the dials 1.05, the line 1.90
        T.bed('engine_cough_001', -17, 0, .95, .01, .10, how='lowpass=f=2600', skip=5.0); T.hit('engine_cough_001', -13, 1.42, 'lowpass=f=2200', 6.2, .55)
        T.bed('wind_door', -25, 0, 4.0, .05, .05, how='lowpass=f=1500', curve=((0, .45), (1.0, .8), (4., 1.7))); T.bed('cabin_rattle_000', -27, 0, 4.0, .02, .05, curve=((0, .8), (.3, 1.6), (.8, .7), (1.5, 1.7), (2., .7), (2.7, 2.0), (3.3, .9), (4, 1.)))
        for t, d in ((.30, -10), (1.50, -13), (2.70, -8)): T.boom(d, t); T.hit('metal_blow_000' if t < 2 else 'metal_blow_002', d - 10, t, 'lowpass=f=1400')
        T.hit('webbing_creak_000', -24, .45, sec=1.2); T.hit('webbing_creak_001', -22, 2.55, sec=1.3); T.beep(-27, .15, 4.0)
        A.bare or T.say('F10', 1.90, -3, 'highpass=f=120')
    if T.shot('m10'):   # she calls, he nods at 1.75 and lets go at 2.62; the next call goes on over the cut
        T.bed('wind_door', -23, -.05, 3.9, .15, .05); T.bed('cabin_rattle_001', -29, 0, 3.9, how='lowpass=f=3000'); T.beep(-31, .27, 3.8); T.hit('cloth_flap', -20, .1, sec=2.7, skip=2.); T.hit('webbing_creak_002', -22, 2.22, sec=.8); T.hit('chute_open_002', -16, 2.82, 'lowpass=f=1500', sec=.8)
        A.bare or (T.say('D027', .10, -3, 'highpass=f=120'), T.say('F11', 2.82, -4, 'highpass=f=160,lowpass=f=6500'))
    if T.shot('m11'): T.bed('wind_door', -18, -.05, 3.85, .05, .08, 'highpass=f=90,equalizer=f=1800:t=q:w=.7:g=-6', 8., ((0, .75), (1.5, .8), (2.1, 1.25), (3.8, .9))); T.bed('cloth_flap', -24, 0, 3.8, .05, .05, skip=6.); T.hit('chute_open_000', -6, 3.55); T.boom(-9, 3.62, 40)
    if T.shot('m12'): T.bed('wind_canopy', -26, -.1, 10., .5, .3); T.hit('webbing_creak_000', -26, .3); T.hit('cloth_flap', -28, 1., 'lowpass=f=2500', 9., 4.); A.bare or T.say('F12', 1.15, -7, 'highpass=f=250,lowpass=f=4200,aecho=.8:.5:180|320:.22|.12')
    if T.shot('m13'): T.hit('webbing_creak_001', -19, .1); T.hit('webbing_creak_002', -21, 2.5, sec=2.4); T.hit('cloth_flap', -24, 0, 'lowpass=f=3500', 14., 4.9)
    if T.shot('m14'):   # the crowns
        T.bed('wind_door', -21, -.3, 1.45, .3, .05); T.hit('branches_whip_000', -8, 0., sec=1.5); T.hit('cloth_rip_000', -12, .60)
        for t, n, d in ((.18, 0, -11), (.55, 3, -10), (.95, 1, -7), (1.32, 5, -5)): T.hit(f'branch_snap_00{n}', d, t)
        T.boom(-3, 1.48, 42, 1.2); T.hit('body_fall_000', -5, 1.46)
    if T.shot('m15'): T.bed('forest_morning', -30, .5, 7.4, 1.8, .5, curve=((.5, .5), (3., 1.), (7., 1.1))); T.hit('tree_creak_000', -30, 1.2); T.hit('cloth_flap', -33, 2.05, 'highpass=f=300,lowpass=f=4000', 3., .9); A.bare or T.say('F13', 2.60, -5, 'highpass=f=120')
    if T.shot('m16'): T.bed('sea_surf', -24, -.6, 6.5, 1.0, .8); T.bed('sea_rocks', -31, 0, 6.0, .8, .8); T.bed('wind_winter', -27, 0, 6.6, .8, .8); T.hit('gull_000', -30, 2.2, 'aecho=.8:.6:240:.25')
    if T.shot('m17'):   # the mix of the five seconds that were liked, as in kino_finish.sh, over the last of the sea
        g = lambda x, db: x * 10 ** (db / 20); b = lambda x, sec, at: T.put(T.a, x[:int(sec * R)], int((T.at['m17'] + at) * R)); fade = lambda x, u, d: x * np.clip(np.arange(len(x)) / R / u, 0, 1)[:, None] * np.clip((len(x) / R - np.arange(len(x)) / R) / d, 0, 1)[:, None]
        T.bed('sea_surf', -42, 0, 5., .5, .8, 'lowpass=f=900'); b(g(fade(read('Fire')[R // 2:][:5 * R], .3, .5), -1), 5, 0); b(g(fade(read('wind_canopy')[5 * R:][:5 * R], .3, .5), -9), 5, 0); b(g(read('cricket_000'), -16), 4.5, .3)
        b(g(fade(read('radio_tuning_000', 'highpass=f=450,lowpass=f=2900')[:int(1.1 * R)], .01, .3), 7), 1.1, 1.33); b(g(fade(read('radio_shortwave', 'highpass=f=450,lowpass=f=2700')[7 * R:][:int(3.1 * R)], .4, .8), 2), 3.1, 1.9)
if __name__ == '__main__':
    P = argparse.ArgumentParser(); P.add_argument('words'); P.add_argument('out'); P.add_argument('--shots', default=','.join(SECS)); P.add_argument('--bare', action='store_true'); P.add_argument('--music', default='', help='what score.py wrote'); A = P.parse_args(); T = Track(A.shots.split(',')); score(T); A.music and T.music(A.music); T.save(A.out)
