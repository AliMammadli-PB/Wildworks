"""Cuts the sounds of the opening film from free recordings on archive.org into Art/film/sound/*.flac (48 kHz).
  python Tools/film_audio.py            downloads what is missing into Saved/archive_audio and cuts
  python Tools/film_audio.py sources    prints the list for docs/ASSET_LICENSES.md
The studio recordings (USC / Sunset Editorial, CC0) are one channel. A wind made two channels wide takes left and right from two different
stretches of the same recording. The geese and the wood were recorded in stereo. Spoken titles on the tapes are kept out by the times below."""
import sys, urllib.parse, urllib.request
import numpy as np, soundfile as sf
import real_audio as R

KEEP, OUT, SITE, CC = R.ART.parents[1] / 'Saved/archive_audio', R.ART.parent / 'film/sound', 'https://archive.org', '_CS_USC.wav'
RED, GOLD, SSE = 'Red_Library_', 'GOLD_TAPE_', 'SSE_Library_'
SOURCES = {
    'cub_cabin': (GOLD + '03_Aircraft-Light_Planes', 'G03-10-Light Plane Piper Cub Interior.wav'),
    'plane_steady': (GOLD + '03_Aircraft-Light_Planes', 'G03-05-Light Plane Steady.wav'),
    'cub': (GOLD + '03_Aircraft-Light_Planes', 'G03-06-Light Plane-Piper Cub.wav'),
    'plane_stops': (GOLD + '03_Aircraft-Light_Planes', 'G03-13-Proctor Light Plane Idles and Stops.wav'),
    'sputter': (GOLD + '01_02_Aircraft-Biplanes', 'G02-20-Biplane Engine Sputters.wav'),
    'sputter_2': (SSE + 'AIRCRAFT', 'PROP/AEROProp_Small fighter prop motor sputters; dive' + CC),
    'fender': (SSE + 'METAL', 'MOVEMENT/METLMvmt_Fender flapping on damaged car; bouncing' + CC),
    'rattling': (RED + 'Metal', 'R16-43-Metal Rattling and Dragging.wav'),
    'geese_near': ('CanadaGeeseHonking_876', '2233-2.mp3'),
    'geese_flock': ('nps-yell-sounds-canadagoose', '01-Canada-Geese.mp3'),
    'goose_wings': (SSE + 'BIRDS', 'MISC/BIRDMisc-WINGS_Goose wing flaps indoors; or indoor fight' + CC),
    'wings': (RED + 'Animals_Birds', 'R21-40b-Bird Wings Flapping.wav'),
    'hood': (SSE + 'METAL', 'IMPACT/METLImpt_Man falling on car hood; foley' + CC),
    'glass': (SSE + 'GLASS', 'BREAK/GLASBrk_Small & medium glass breaking; many takes' + CC),
    'tornado': (SSE + 'WIND', 'DESIGNED/WINDDsgn_Tornado wind; canvas wind machine' + CC),
    'whistling': (RED + 'Nature_Wind', 'R22-14-Classic Whistling Wind.wav'),
    'parachute': (GOLD + '39_Miscellaneous', 'G39-19-Parachute Swish Snap.wav'),
    'tarp': (RED + 'Foley_Props_3', 'R24-18-Tent or Tarp Whoosh.wav'),
    'flutter': (RED + 'Foley_Props_5', 'R27-32-Heavy Cloth Fluttering or Torch.wav'),
    'saddle': (RED + 'Foley_Props_4', 'R26-20-Foley Saddle Leather and Chains.wav'),
    'paper': (RED + 'Foley_Props_4', 'R20-12-Paper Rips.wav'),
    'clicks': (SSE + 'MECHANICAL', 'CLICK/MECHClik_Metal clicks; several takes' + CC),
    'limb': (RED + 'Foley_Props_4', 'R27-08-Snap and Break Large Stick or Limb.wav'),
    'brush': (RED + 'Animals_Horses_1', 'R12-56-Horse Moves Through Heavy Brush.wav'),
    'twigs': (RED + 'Foley_Props_3', 'R22-38-Crush Leaves and Twigs.wav'),
    'bodyfall': (GOLD + '24_Body_Falls', 'G24-02-Body Fall on Dirt.wav'),
    'black_forest': ('aporee_44034_50101', 'RoteLache.wav'),
    'shortwave': (SSE + 'COMMUNICATIONS', 'STATIC/COMStatic_Shortwave radio with electrical noises &' + CC),
    'oscillator': (RED + 'Communications', 'R18-11-Oscillator Tuning.wav'),
}
# One stretch: name, source, from, to, fade in, fade out, RMS in dB
PIECES = [
    ('plane_pass', 'cub', 4, 24, .5, 3, -20),
    ('engine_cough_000', 'sputter', 17, 37.7, .3, .08, -18), ('engine_cough_001', 'sputter_2', .45, 7.55, .02, .05, -18), ('engine_stop', 'plane_stops', 172, 187, .5, 1.5, -18),
    ('geese_near', 'geese_near', .02, 8.5, .05, .4, -20), ('geese_flock', 'geese_flock', 3.3, 42, .5, 6, -24),
    ('wing_beats_000', 'goose_wings', .3, 3.7, .05, .3, -20), ('wing_beats_001', 'wings', 12.95, 16.5, .02, .1, -20),
    *[(f'metal_blow_{i:03d}', 'hood', a, a + .95, .003, .3, -20) for i, a in enumerate([34.46, 36.05, 37.65, 39.4])],
    *[(f'glass_crack_{i:03d}', 'glass', a, b, .003, .15, -22) for i, (a, b) in enumerate([(17.36, 18), (43.38, 44.2), (48.33, 49.6)])],
    *[(f'chute_open_{i:03d}', s, a, b, .02, .4, -18) for i, (s, a, b) in enumerate([('parachute', 4.7, 6.0), ('parachute', 11.4, 12.7), ('tarp', 4.3, 5.9), ('tarp', 8.2, 9.8)])],
    *[(f'webbing_creak_{i:03d}', 'saddle', a, b, .1, .3, -24) for i, (a, b) in enumerate([(2.2, 5.4), (6.4, 9.8), (19.6, 23.0)])],
    ('cloth_rip_000', 'paper', 7.45, 7.98, .02, .08, -18), ('cloth_rip_001', 'paper', 10.15, 10.45, .01, .06, -18),
    *[(f'click_{i:03d}', 'clicks', a, a + .4, .002, .15, -24) for i, a in enumerate([6.45, 8.15, 10.45, 12.62])],
    *[(f'branch_snap_{i:03d}', 'limb', a, b, .005, .2, -20) for i, (a, b) in enumerate([(.25, .95), (3.22, 3.95), (6.35, 7.1), (9.6, 10.4), (13.05, 13.8), (15.7, 16.3)])],
    ('branches_whip_000', 'brush', 8, 14, .1, .5, -20), ('branches_whip_001', 'brush', 24, 30, .1, .5, -20), ('branches_whip_002', 'twigs', 5.2, 7.2, .1, .3, -20), ('branches_whip_003', 'twigs', 14.35, 16.1, .05, .2, -20),
    *[(f'body_fall_{i:03d}', 'bodyfall', a, b, .03, .3, -18) for i, (a, b) in enumerate([(4.6, 5.8), (8.15, 9.3), (11.1, 12.2)])],
    ('radio_shortwave', 'shortwave', .02, 11.8, .05, .1, -24), ('radio_tuning_000', 'oscillator', 8.85, 13.5, .02, .05, -24), ('radio_tuning_001', 'oscillator', 17.3, 23.6, .02, .05, -24),
]
# Loops: name, source, stretches for the left (or only) channel, for the right one, seconds the end fades into the start, RMS in dB
LOOPS = [
    ('plane_cabin', 'cub_cabin', [(23.2, 43.2)], None, 1.5, -20), ('plane_outside', 'plane_steady', [(60, 82)], None, 2, -20),
    ('cabin_rattle_000', 'fender', [(3, 14.5)], None, .5, -22), ('cabin_rattle_001', 'rattling', [(.2, 6.6), (8.9, 14.8)], None, .3, -22),
    ('wind_door', 'tornado', [(0, 22)], [(7, 29)], 2, -18), ('wind_canopy', 'whistling', [(.8, 22.3)], [(11, 32.5)], 1.5, -24),
    ('cloth_flap', 'flutter', [(1, 22.5)], None, .5, -20), ('forest_morning', 'black_forest', [(25, 59)], None, 2, -30),
]
have = {}


def sound(name):
    if name in have: return have[name]
    item, file = SOURCES[name]; p = KEEP / f"{name}.{file.rsplit('.', 1)[1]}"
    if not p.exists():
        KEEP.mkdir(parents=True, exist_ok=True); print('download', item, file)
        p.write_bytes(urllib.request.urlopen(f'{SITE}/cors/{item}/{urllib.parse.quote(file)}', timeout=300).read())
    a, sr = sf.read(str(p), always_2d=True)
    if a.shape[1] > 1 and np.std(a[:, 0] - a[:, 1]) < .01 * np.std(a.sum(1)): a = a[:, :1]   # the same thing twice
    if sr != R.RATE:
        n = int(round(len(a) * R.RATE / sr)); f = np.fft.rfft(a, axis=0); g = np.zeros((n // 2 + 1, a.shape[1]), complex)
        k = min(len(f), len(g)); g[:k] = f[:k]; a = np.fft.irfft(g, n, axis=0) * n / len(a)
    have[name] = R.band(a, 200 if name == 'black_forest' else 50, 18000)
    return have[name]


def join(a, stretches, blend):
    n = int(blend * R.RATE); t = np.linspace(0, np.pi / 2, n)[:, None]; out = []
    parts = [a[int(x * R.RATE):int(y * R.RATE)] for x, y in stretches]
    for i, p in enumerate(parts):
        before = parts[i - 1][-n:]; p = p[:-n].copy(); p[:n] = p[:n] * np.sin(t) + before * np.cos(t); out.append(p)
    return np.concatenate(out)


def save(name, a):
    OUT.mkdir(parents=True, exist_ok=True); sf.write(OUT / f'{name}.flac', a, R.RATE, subtype='PCM_16')
    print(f'{name}: {len(a) / R.RATE:.2f} s, {a.shape[1]} ch, rms {20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-9):.1f} dB, peak {np.abs(a).max():.2f}')


def main():
    for name, src, x, y, i, o, loud in PIECES: save(name, R.level(R.edges(sound(src)[int(x * R.RATE):int(y * R.RATE)], i, o), loud))
    for name, src, left, right, blend, loud in LOOPS:
        y = join(sound(src), left, blend)
        if right: y = np.concatenate([y, join(sound(src), right, blend)], 1); y /= np.sqrt((y ** 2).mean(0)); y *= .1
        save(name, R.level(y, loud))


def sources():
    use = {}
    for n, s, *_ in PIECES + LOOPS: use.setdefault(s, set()).add(n[:-4] if n[-3:].isdigit() else n)
    for s, (item, file) in SOURCES.items(): print(f"  - {', '.join(sorted(use[s]))}: \"{file.rsplit('/', 1)[-1].rsplit('.', 1)[0]}\", {SITE}/details/{item}")


if __name__ == '__main__': sources() if sys.argv[1:] == ['sources'] else main()
