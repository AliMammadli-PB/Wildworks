"""The large generator's sound: start, loop and stop for the game, and the whole track for the film of it (Art/blender/gen_film.py keeps the same times).
  python Tools/generator_audio.py [FILM.wav]      reads Art/audio/src/generator, writes Art/audio/real/gen_start_000, LoopGenBig and gen_stop_000 (.flac)
Recordings, all CC0 (sources in docs/ASSET_LICENSES.md); what is made here is the hum of the mains and the way everything is joined.
The loop has no seam: each recording is laid over itself where it ends, and the hum has a whole number of waves in it."""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt
ROOT = Path(__file__).resolve().parents[1]; SRC = ROOT / 'Art/audio/src/generator'; OUT = ROOT / 'Art/audio/real'; sys.path.insert(0, str(ROOT / 'Art/blender'))
from gen_film import WHEN, LONG, speed, way, ease, lamp
R = 48000; LOOP = 8.
def load(name):
    x, r = sf.read(SRC / name, dtype='float64', always_2d=True); x = x.mean(1); x = np.interp(np.arange(int(len(x) * R / r)) * r / R, np.arange(len(x)), x); return x - x.mean()
def cut(x, lo=None, hi=None):
    if lo: x = sosfilt(butter(2, lo, 'high', fs=R, output='sos'), x)
    if hi: x = sosfilt(butter(2, hi, 'low', fs=R, output='sos'), x)
    return x
def level(x, to): return x * to / np.sqrt((x ** 2).mean())
def ring(x, n, over=.6): # n samples that run into their own beginning, at even loudness
    k = int(over * R); assert len(x) >= k * 2; out = x[:min(len(x), n + k)]
    while len(out) < n + k: w = np.linspace(0, 1, k); out = np.concatenate([out[:-k], out[-k:] * np.sqrt(1 - w) + x[:k] * np.sqrt(w), x[k:]])
    out = out[:n + k].copy(); w = np.linspace(0, 1, k); out[:k] = out[:k] * np.sqrt(w) + out[n:n + k] * np.sqrt(1 - w); return out[:n]
def read(x, at): i = np.floor(at).astype(int); f = at - i; n = len(x); return x[i % n] * (1 - f) + x[(i + 1) % n] * f   # a ring read at any speed
def hum(t): return sum(a * np.sin(2 * np.pi * f * t + p) for f, a, p in ((50, .5, 0), (100, 1., .4), (200, .42, 1.1), (300, .22, 2.), (400, .10, .3), (600, .14, 1.7), (800, .07, .9), (1200, .05, 2.6)))   # mains: coils sing at twice fifty
def layers():
    n = int(LOOP * R); return dict(engine=level(ring(load('LoopFuelGen.flac'), n), .13), clatter=level(ring(cut(load('LoopFuelGen.flac'), 1100, 9000), n), .036), low=level(ring(cut(load('loop_generator_1.mp3'), 28), n), .055), sheet=level(ring(cut(load('sfx100v2_loop_machine_04.ogg'), 500, 7000), n), .020), air=level(ring(cut(slow(load('fan_interval.wav'), .45), 40, 2500), n) + ring(level(cut(np.random.default_rng(1).standard_normal(n + R), 90, 700), .05), n), .05))
def once(track, x, t, a=1.): i = int(t * R); x = x[:len(track) - i]; track[i:i + len(x)] += x * a / np.abs(x).max()
def slow(x, k): return np.interp(np.arange(0, len(x) - 1, k), np.arange(len(x)), x)
def tail(x, s=.02): k = int(s * R); x = x.copy(); x[-k:] *= np.linspace(1, 0, k); return x
def track(near): # the whole run; near(t): 0 behind closed doors .. 1 in front of the open engine
    n = int(LONG * R); t = np.arange(n) / R; g = np.arange(0, LONG + .02, .01); v = np.interp(t, g, [speed(a) for a in g]); L = layers(); w = WHEN; out = np.zeros(n)
    at = np.cumsum(.30 + .70 * np.clip(v, 0, 1.1)); at = at * 1.0; run = np.interp(t, g, [ease((a - w['fire']) / .25) * (1 - ease((a - 15.3) / 1.1)) for a in g]); open_ = near(t)
    e = read(L['engine'], at) * run * (.55 + .45 * v) * (1 + .9 * np.exp(-np.clip(t - w['fire'] - .1, 0, None) / .3)); dull = cut(e, None, 900); out += (dull * 1.15 * (1 - open_) + e * open_) * (.72 + .5 * open_)
    out += read(L['clatter'], at) * run * (.3 + .7 * v) * (.12 + 1.1 * open_)   # valves and injectors: what one hears only before the open bay
    out += read(L['low'], at) * run * (.4 + .6 * v); out += read(L['sheet'], at) * run * v * (.35 + .9 * open_) * (1 + 1.6 * np.exp(-((t - w['full']) / .5) ** 2))
    fans = np.interp(t, g, [ease((a - 4.3) / 2.) * (1 - ease((a - 15.2) / 2.8)) for a in g]); out += read(L['air'], np.cumsum(.35 + .65 * fans)) * fans * 1.1
    on = np.interp(t, g, [ease((a - w['ready']) / .25) * (.45 + .55 * ease((a - w['full'] + .4) / .5)) * (1 - .75 * ease((a - w['off']) / .4)) for a in g]); out += hum(t) * on * .036
    crank = np.interp(t, g, [ease((a - w['crank']) / .12) * (1 - ease((a - w['fire'] - .15) / .25)) for a in g]); pulse = .55 + .45 * np.sin(2 * np.pi * 5.2 * (t - w['crank'])); out += read(L['engine'], np.cumsum(.42 + .10 * pulse)) * crank * (.25 + .55 * pulse) + read(level(cut(load('qubodup-edev.flac'), 200), .10), np.cumsum(1.15 + .22 * pulse)) * crank * .5
    a = {k: load(f) for k, f in dict(relay='switch_01.ogg', relay2='sfx100v2_switch_01.ogg', valve='sfx100v2_air_02.ogg', lid='sfx100v2_metal_02.ogg', clank='slam_03.ogg', door='door_close_03.ogg').items()}
    once(out, a['relay'], w['ready'] - .01, .30); once(out, a['relay2'], w['ready'] + .13, .16); once(out, slow(a['relay'], .8), w['run'] - .01, .26); once(out, a['relay2'], w['run'] + .14, .14); once(out, cut(a['valve'], None, 6000), w['crank'] - .28, .10); once(out, slow(a['clank'], .85), w['crank'], .22)
    once(out, slow(a['lid'], .8), w['fire'] + .08, .13); r = np.random.default_rng(2); [once(out, slow(cut(a['lid'], 900), r.uniform(.7, 1.)), s, r.uniform(.012, .03)) for s in np.arange(w['fire'] + .3, w['off'], .137)]   # the lid of the stack dances
    once(out, slow(a['relay'], .9), w['off'] - .01, .28); once(out, slow(a['lid'], .72), 15.35, .16); once(out, slow(a['lid'], .8), 15.49, .06); once(out, slow(a['door'], .7), w['still'] - .05, .18); once(out, a['relay'], w['dark'] - .01, .24)
    yard = np.random.default_rng(9).standard_normal(n); out += level(cut(cut(yard, 60, 500), None, 400), .0035)   # never quite silent out of doors
    return cut(out, 25)
def finish(x, peak=.89): x = np.tanh(x * 1.25) / 1.25; return x * peak / np.abs(x).max()
if __name__ == '__main__':
    g = np.arange(0, LONG + .05, .05); far = np.array([np.linalg.norm(np.array(way(min(a, LONG), 1)) - (1.6, -.4, 1.5)) for a in g]); f = track(lambda t: np.interp(t, g, np.clip(1.25 - (far - 2.6) / 6.5, .12, 1)))
    if len(sys.argv) > 1: # the film's own balance, for small speakers too: one hears the current before the engine is there, and the metal while it runs
        s_ = np.arange(len(f)) / R; w_ = WHEN; quiet = np.clip(1 - (s_ - w_['crank'] + .3) / .35, 0, 1) + .55 * np.clip((s_ - w_['still'] + .2) / .5, 0, 1); live = np.clip((s_ - w_['fire'] + .1) / .5, 0, 1) * np.clip((w_['still'] - s_) / 1., 0, 1)
        tick = load('switch_01.ogg'); last = lamp(0, w_['run'], w_['dark'], 2)
        for s0 in np.arange(w_['run'] - .05, w_['run'] + 1.2, 1 / 30): # a tick each time the tubes strike
            now = lamp(s0, w_['run'], w_['dark'], 2)
            if now - last > .25: once(f, cut(slow(tick, 1.7), 1500), s0, .035)
            last = now
        f = f * (1 + 1.9 * quiet); f = f + cut(cut(f, 300), None, 3000) * .95 * live
    if len(sys.argv) > 1: # two channels: a breath of the yard, and a slow drift between the ears
        x = finish(f); d = int(.011 * R); echo = cut(np.concatenate([np.zeros(d), x[:-d]]), None, 2500) * .22; echo2 = cut(np.concatenate([np.zeros(2 * d), x[:-2 * d]]), None, 2000) * .22; s = np.stack([x + echo, x + echo2], 1); s[:int(.05 * R)] *= np.linspace(0, 1, int(.05 * R))[:, None]; s[-int(.3 * R):] *= np.linspace(1, 0, int(.3 * R))[:, None]; sf.write(sys.argv[1], s * .89 / np.abs(s).max(), R, subtype='PCM_24')
    whole = track(lambda t: 0 * t + .8); n = int(LOOP * R); L = layers(); t = np.arange(n) / R; loop = L['engine'] * 1.12 + L['clatter'] + L['low'] + L['sheet'] * 1.07 + L['air'] * 1.1 + hum(t) * .036; k = int(.5 * R); w = np.linspace(0, 1, k)
    start = whole[int(.95 * R):int(6.6 * R)].copy(); start[-k:] = start[-k:] * np.sqrt(1 - w) + loop[-k:] * np.sqrt(w); stop = whole[int((WHEN['off'] - .5) * R):int(17.6 * R)].copy(); stop[:k] = stop[:k] * np.sqrt(w) + loop[:k] * np.sqrt(1 - w)
    top = max(np.abs(q).max() for q in (start, loop, stop)); [sf.write(OUT / (dict(Start='gen_start_000', Loop='LoopGenBig', Stop='gen_stop_000')[m] + '.flac'), tail(q, .02) * .89 / top if m == 'Stop' else q * .89 / top, R, subtype='PCM_16') for m, q in dict(Start=start, Loop=loop, Stop=stop).items()]
    print({m: round(len(q) / R, 2) for m, q in dict(start=start, loop=loop, stop=stop).items()})
