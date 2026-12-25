"""Cuts sounds for the game from old film studio recordings: the USC / Sunset Editorial sound effects libraries on archive.org, CC0.
  python Tools/archive_audio.py            downloads what is missing into Saved/archive_audio and writes Art/audio/real/*.flac
  python Tools/archive_audio.py rain owl pick_stone   only these loops, pieces and strikes
  python Tools/archive_audio.py sources    prints the list for docs/ASSET_LICENSES.md
Many of these tapes start with a spoken title or a test tone: the times below keep clear of them. The cutting itself is real_audio.py's."""
import json, sys, urllib.parse, urllib.request
from pathlib import Path
import numpy as np
import real_audio as R

KEEP = R.ART.parents[1] / 'Saved/archive_audio'
SITE = 'https://archive.org'
CC = '_CS_USC.wav'
# name: (item on archive.org, file)
SOURCES = {
    'axe_near': ('Red_Library_Tools', 'R15-11-Axe Thuds.wav'),
    'axe_two': ('SSE_Library_WOOD', 'IMPACT/WOODImpt_Two people chopping a tree with axes' + CC),
    'splinter': ('Red_Library_Creaks', 'R27-16-Wood Splinters and Creaks.wav'),
    'smash': ('Red_Library_Foley_Props_2', 'R22-32-Chop and Smash Wood Objects.wav'),
    'sticks': ('Red_Library_Foley_Props_5', 'R27-14-Break Sticks and Twigs.wav'),
    'tree_1': ('Red_Library_Nature_Rain', 'R22-33-Tree Falls and Hits Ground.wav'),
    'tree_2': ('Red_Library_Nature_Rain', 'R22-44-Tree Falls and Hits Ground.wav'),
    'tree_3': ('GOLD_TAPE_26_Crashes', 'G26-24-Tree Crashes.wav'),
    'creaks': ('Red_Library_Foley_Props_3', 'R22-45-Big Wood Creaks.wav'),
    'jump': ('Red_Library_Water_2', 'R23-45-Jumping Into Water.wav'),
    'splashing': ('Red_Library_Water_1', 'R23-06-Man Splashing.wav'),
    'grunts': ('Red_Library_Voices_Men_2', 'R19-16-Male Grunts.wav'),
    'pain': ('Red_Library_Fights', 'R15-29-Man Grunting in Pain.wav'),
    'strain': ('Red_Library_Voices_Men_2', 'R27-23-Man Grunts and Strains.wav'),
    'snort': ('Red_Library_Animals_Horses_1', 'R13-04-Horse Snort.wav'),
    'snorts': ('GOLD_TAPE_38_Horses', 'G38-16-Four Horse Snorts.wav'),
    'pig': ('Red_Library_Animals_Farm', 'R01-56-Pig Snorts and Squeals.wav'),
    'bear': ('Red_Library_Animals_Misc', 'R19-13-Bear Roaring.wav'),
    'gull': ('Red_Library_Animals_Birds', 'R01-71-Close up Seagull.wav'),
    'wolf': ('SSE_Library_ANIMALS', 'DOG WILD/ANMLWdog_Wolf howls with reverb' + CC),
    'dog_growl': ('SSE_Library_ANIMALS', 'DOG/ANMLDog_Dog barks; growls; whines' + CC),
    'dog_snarl': ('SSE_Library_ANIMALS', 'DOG/ANMLDog_Dog whines; whimpers; snarls' + CC),
    'snow': ('Red_Library_Footsteps_2', 'R10-35-Footsteps in Deep Snow.wav'),
    'snowfall': ('SSE_Library_SNOW', 'IMPACT/SNOWImpt_Body falls in hard snow' + CC),
    'wind_winter': ('Red_Library_Nature_Wind', 'R27-28-Big Cold Winter Wind.wav'),
    'wind_arctic': ('SSE_Library_WIND', 'GENERAL/WIND_Cold Arctic wind' + CC),
    'thunder_roll': ('SSE_Library_WEATHER', 'THUNDER/THUN_Rolling thunder rumble' + CC),
    'thunder_claps': ('SSE_Library_WEATHER', 'THUNDER/THUN_Thunder claps with long ring out; variation' + CC),
    'thunder_far': ('SSE_Library_WEATHER', 'THUNDER/THUN_Thunder; long distant rolling sound' + CC),
    'thunder_dull': ('SSE_Library_WEATHER', 'THUNDER/THUN_Thunderclap; strong but dull; could be explo' + CC),
    'surf': ('SSE_Library_WATER', 'SURF/WATRSurf_Surf; medium distance; loopable' + CC),
    'rocks': ('GOLD_TAPE_53_54_Water', 'G53-10-Surf on Rocks.wav'),
    'ship': ('Red_Library_Creaks', 'R28-03-Large Wood Ship Creaking.wav'),
    'horn_ship': ('GOLD_TAPE_37_Horns', 'G37-08-Ship Horn.wav'),
    'horn_fog': ('SSE_Library_HORNS', 'AIR POWERED/HORNAir_Fog horn with echo' + CC),
    'steamboat': ('GOLD_TAPE_22_Boats', 'G22-24-Steam Boat or Barge.wav'),
    'jackhammer': ('SSE_Library_TOOLS', 'PNEUMATIC/TOOLPneu_Pneumatic jack hammer; not much detail' + CC),
    'pounding': ('SSE_Library_MACHINES', 'INDUSTRIAL/MACHInd_Metallic pounding in factory' + CC),
    'clatter': ('GOLD_TAPE_40_Motors', 'G40-08-Large Clattering Machines.wav'),
    'belt': ('Red_Library_Machines_2', 'R29-19-Conveyor Belt with Workers or Large Machine.wav'),
    'builder': ('Red_Library_Machines_1', 'R16-23-Construction Motor Running.wav'),
    'grinder': ('SSE_Library_MACHINES', 'APPLIANCE/MACHAppl_Garbage disposal grinding hard objects' + CC),
    'drum': ('SSE_Library_MACHINES', 'INDUSTRIAL/MACHInd_Large machine cycle; turning drum or dryer' + CC),
    'stones': ('SSE_Library_ROCKS', 'CRASH & DEBRIS/ROCKCrsh_Heavy stone falling onto stone' + CC),
    'pump': ('GOLD_TAPE_39_Miscellaneous', 'G39-12-Noisy Water Pump.wav'),
    'boil': ('GOLD_TAPE_39_Miscellaneous', 'G39-25-Oil Boil.wav'),
    'furnace': ('Red_Library_Ambience_3', 'R22-40-Factory Ambience - Large Furnace.wav'),
    'flame': ('Red_Library_Fire', 'R09-60-Furnace Flame.wav'),
    'steam': ('SSE_Library_TRAINS', 'STEAM/TRNSteam_Old steam engine train idling and pumping' + CC),
    'generator': ('SSE_Library_MACHINES', 'INDUSTRIAL/MACHInd_Generator building' + CC),
    'diesel': ('GOLD_TAPE_40_Motors', 'G40-14-Diesel Engine.wav'),
    'oilfield': ('SSE_Library_AMBIENCE', 'INDUSTRIAL/AMBInd-OIL FIELD_Oil field background' + CC),
    'windmill': ('SSE_Library_MACHINES', 'ANTIQUE/MACHAntq-WINDMILL_Windmill turning and creaking' + CC),
    'highspeed': ('Red_Library_Machines_2', 'R29-06-Mechanical Machine Constant High-Speed Running.wav'),
    'fan': ('SSE_Library_MACHINES', 'HVAC/MACHHvac_Loud exhaust fan in large interior space' + CC),
    'cough': ('Red_Library_Voices_Men_1', 'R15-24-Man Clearing Throat and Coughing.wav'),
    'cough_once': ('Red_Library_Voices_Men_1', 'R15-25-Man Coughing Once.wav'),
    'ducks': ('Red_Library_Animals_Birds', 'R30-32-Ducks Quack on Pond.wav'),
    'wings': ('GOLD_TAPE_12_Animals', 'G12-31-Wings Flapping.wav'),
    'frogs': ('Red_Library_Animals_Misc', 'R01-44-Frogs Croaking.wav'),
    'frogs_two': ('Red_Library_Animals_Misc', 'R28-20-Two Frogs Chirping.wav'),
    'cricket': ('Red_Library_Animals_Misc', 'R24-14-Cricket Chirps Outside.wav'),
    'gurgle': ('Red_Library_Water_1', 'R13-57-Heavy Water Gurgles.wav'),
    'fire': ('Red_Library_Fire', 'R09-67-Small Crackling Fire.wav'),
    'wind': ('SSE_Library_WIND', 'GENERAL/WIND_Steady wind' + CC),
    'owl': ('Red_Library_Animals_Birds', 'R01-27-Great Horned Owl Hoot.wav'),
    'stone_iron': ('Red_Library_Tools', 'R26-21-Metal Hand Tools on Stone.wav'),
    'stone_dig': ('Red_Library_Tools', 'R29-01-Dig Tunnel with Pick and Shovel.wav'),
    'rain_concrete': ('GOLD_TAPE_39_Miscellaneous', 'G39-22-Rain on Concrete.wav'),
    'rain_pool': ('Red_Library_Nature_Rain', 'R30-25-Strange Rain into Water.wav'),
    'rain_hard': ('Red_Library_Nature_Rain', 'R22-16-Rain on Hard Surface.wav'),
    'rain_steady': ('Red_Library_Nature_Rain', 'R30-25a-Steady Heavy Rain.wav'),
    'rain_pour': ('Red_Library_Nature_Rain', 'R23-32-Rain Downpour.wav'),
    'rain_flat_roof': ('SSE_Library_RAIN', 'INTERIOR/RAINInt_Rain on a flat roof' + CC),
}
# Blows: (name, source, [starts], longest)
HITS = [
    ('chop_hit', 'axe_near', [1.53, 4.77, 7.54, 9.25, 10.84, 11.78], .5),
    ('chop_hit', 'axe_two', [1.76, 3.32, 4.33, 4.74, 5.6, 6.3, 6.92, 7.63, 8.07, 10.5, 12.9, 13.35, 14.65, 15.5], .4),
    ('chop_crack', 'splinter', [.33, 8.25, 14.5], .6), ('chop_crack', 'smash', [6.98], .7),
    ('chop_branch', 'sticks', [3.78, 6.2, 9.4, 11.4, 14.0, 17.3], .6),
    ('snow_step', 'snow', None, .42),
    ('snow_fall', 'snowfall', [5.0, 10.65, 16.5], .9),
]
# A pick on rock: the ring of iron on stone, and under it the thud of a pick in a tunnel. (name, ring, [starts], thud, [starts], dB of the thud against the ring, longest)
STRIKES = [('pick_stone', 'stone_iron', [2.19, 4.62, 7.53, 10.50, 17.11, 20.14, 23.16], 'stone_dig', [1.27, 3.74, 5.91, 7.83], -3, .5)]
# One stretch: (name, source, from, to, fade in, fade out, loudness)
PIECES = [
    *[(f'chop_thud_{i:03d}', s, a, a + 2.4, .15, 1.2, -18) for i, (s, a) in enumerate([('tree_2', 10.9), ('tree_2', 22.2), ('tree_3', 21.4), ('tree_3', 34.3), ('tree_3', 47.7)])],
    ('chop_rush_000', 'tree_1', 5.1, 8.3, .1, .8, -20), ('chop_rush_001', 'tree_2', 7.75, 10.9, .1, .6, -20), ('chop_rush_002', 'tree_2', 19.1, 22.2, .1, .6, -20),
    *[(f'tree_creak_{i:03d}', 'creaks', a, a + 1.3, .05, .3, -22) for i, a in enumerate([6.8, 8.8, 11.0, 15.0, 16.8, 19.2, 21.3, 24.0])],
    ('splash_big_000', 'jump', 1.05, 3.5, .005, 1.2, -18), ('splash_big_001', 'splashing', .32, 1.8, .005, .9, -18),
    ('hurt_000', 'grunts', 3.45, 3.78, .01, .08, -18), ('hurt_001', 'grunts', 7.1, 7.45, .01, .08, -18), ('hurt_002', 'grunts', 9.1, 9.42, .01, .08, -18),
    ('hurt_003', 'grunts', 4.42, 4.95, .01, .1, -16), ('hurt_004', 'grunts', .3, .8, .01, .1, -16), ('hurt_005', 'grunts', 1.98, 2.7, .01, .12, -16),
    *[(f'pain_{i:03d}', 'pain', a, b, .01, .1, -17) for i, (a, b) in enumerate([(.75, 1.1), (5.65, 6.05), (13.5, 14.05), (17.2, 17.85)])],
    *[(f'effort_{i:03d}', 'strain', a, b, .02, .1, -20) for i, (a, b) in enumerate([(1.78, 2.1), (4.8, 5.4), (6.4, 7.0), (12.4, 13.0), (18.8, 19.8)])],
    ('stag_snort_000', 'snort', .93, 1.8, .01, .15, -17), ('stag_snort_001', 'snorts', 4.33, 4.8, .01, .1, -17), ('stag_snort_002', 'snorts', 8.5, 9.0, .01, .1, -17),
    ('boar_000', 'pig', .75, 2.3, .03, .2, -18), ('boar_001', 'pig', 2.6, 3.9, .03, .15, -18),
    ('bear_roar_000', 'bear', 2.3, 3.0, .03, .15, -16), ('bear_roar_001', 'bear', 3.22, 6.0, .03, .8, -16),
    ('gull_000', 'gull', .55, 1.05, .02, .08, -20), ('gull_001', 'gull', 1.87, 2.85, .02, .1, -20), ('gull_002', 'gull', 3.55, 4.72, .02, .1, -20),
    ('wolf_howl_000', 'wolf', 1.15, 7.0, .05, 1, -20), ('wolf_howl_001', 'wolf', 7.2, 12.5, .05, 1, -20), ('wolf_howl_002', 'wolf', 17.2, 22.5, .05, 1, -20),
    *[(f'wolf_growl_{i:03d}', 'dog_growl', a, b, .06, .25, -20) for i, (a, b) in enumerate([(32.3, 34.4), (35.05, 36.75), (65.1, 67.15)])],
    *[(f'wolf_snap_{i:03d}', 'dog_growl', a, b, .03, .2, -16) for i, (a, b) in enumerate([(29.9, 30.95), (15.95, 17.4), (57.25, 58.7)])],
    *[(f'wolf_yelp_{i:03d}', 'dog_snarl', a, b, .01, .2, -17) for i, (a, b) in enumerate([(7.5, 8.3), (11.45, 12.6)])],
    ('thunder_near_000', 'thunder_claps', 0, 15, .004, 6, -17), ('thunder_near_001', 'thunder_dull', .08, 10.4, .004, 3, -17),
    ('thunder_far_000', 'thunder_far', .1, 15.6, .3, 4, -22), ('thunder_far_001', 'thunder_roll', .3, 11, .8, 4, -22), ('thunder_far_002', 'thunder_roll', 11, 21, .9, 3.5, -22),
    ('ship_horn_000', 'horn_ship', 6.55, 11.4, .03, .6, -20), ('ship_horn_001', 'horn_fog', .1, 7.0, .02, 1.5, -20),
    ('cough_000', 'cough', .35, 1.1, .01, .1, -18), ('cough_001', 'cough', 1.85, 2.65, .01, .1, -18), ('cough_002', 'cough_once', 2.15, 2.85, .01, .1, -18), ('cough_003', 'cough_once', 3.02, 3.55, .01, .1, -18),
    *[(f'bird_burst_{i:03d}', 'wings', a, a + 2.8, .02, 1.8, -20) for i, a in enumerate([10.7, 18.9, 26.9, 33.8])],   # off it goes: loud at once, then further and further away
    *[(f'duck_{i:03d}', 'ducks', a, b, .03, .25, -21) for i, (a, b) in enumerate([(.95, 2.3), (4.7, 6.1), (8.6, 10.2), (11.1, 12.7)])],
    *[(f'frog_{i:03d}', s, a, b, .02, .12, -22) for i, (s, a, b) in enumerate([('frogs', 2.75, 4.6), ('frogs', 9.95, 11.25), ('frogs_two', 4.85, 6.0), ('frogs_two', 10.4, 12.2)])],
    *[(f'cricket_{i:03d}', 'cricket', a, b, .02, .06, -26) for i, (a, b) in enumerate([(3.9, 5.5), (5.52, 7.5), (7.84, 10.22), (10.88, 12.0)])],
    ('owl_000', 'owl', 2.55, 5.15, .03, .25, -24), ('owl_001', 'owl', 6.55, 9.1, .03, .2, -24),
    *[(f'belly_{i:03d}', 'gurgle', a, b, .06, .3, -24) for i, (a, b) in enumerate([(1., 1.9), (4.2, 5.3), (8., 8.8)])],   # the game plays them at half the speed
]
# Loops: (name, loudness, seconds the end fades into the start, layers of (source, [stretches], dB against the first))
LOOPS = [
    ('LoopMiner', -26, .12, [('jackhammer', [(13.7, 15.9), (17.0, 19.2), (20.4, 22.6), (23.8, 25.9)], 0)]),
    ('LoopPress', -26, .3, [('pounding', [(20.4, 26.0), (30.0, 33.8)], 0)]),
    ('LoopAssembler', -26, 1.5, [('clatter', [(10, 23.5)], 0)]),
    ('LoopPump', -26, 1, [('pump', [(3, 14)], 0)]),
    ('LoopRefinery', -26, 1.5, [('boil', [(5, 18.5)], 0), ('generator', [(3, 16.5)], -6)]),
    ('LoopSmelter', -26, 1.5, [('furnace', [(4, 17.5)], 0)]),
    ('LoopCoalGen', -26, .14, [('steam', [(0, 7.04)], 0), ('flame', [(2, 9.04)], -4)]),
    ('LoopFuelGen', -26, 1.5, [('diesel', [(36, 48.5)], 0)]),
    ('LoopOilRig', -26, 1.5, [('oilfield', [(20, 35.5)], 0)]),
    ('LoopWindmill', -26, 1, [('windmill', [(.3, 9.3)], 0)]),
    ('LoopDrone', -26, 1.5, [('highspeed', [(10, 21.5)], 0)]),
    ('LoopServer', -28, 1.5, [('fan', [(12, 23.5)], 0)]),
    ('Fire', -32, 2, [('fire', [(1.5, 26.8)], 0)]),      # these two as loud as the loops made of noise that they replace
    ('Wind', -43, 2, [('wind', [(.3, 16.2)], 0)]),
    ('wind_winter', -26, 2, [('wind_winter', [(21, 53)], 0)]),
    ('wind_arctic', -26, 2, [('wind_arctic', [(15.5, 28)], 0)]),
    ('sea_surf', -26, 2, [('surf', [(0, 41.6)], 0)]),
    ('sea_rocks', -26, 2.5, [('rocks', [(52, 92)], 0)]),
    ('ship_creak', -28, 2, [('ship', [(18, 50)], 0)]),
    ('ship_engine', -26, 1, [('steamboat', [(10, 25)], 0)]),
    ('rain_light', -27, 3, [('rain_concrete', [(27, 67)], 0)]),                                    # single drops can be told apart; how loud each rain is, the game says
    # (a second layer goes round a whole number of times in the first, or it would jump at the seam)
    ('rain', -27, 3, [('rain_pool', [(1.5, 40.5)], 0), ('rain_hard', [(3.7, 24.7)], -5)]),
    ('rain_heavy', -27, 3, [('rain_steady', [(13.5, 43.5)], 0), ('rain_pour', [(9, 25.5)], -3)]),
    ('rain_roof', -27, 2.5, [('rain_flat_roof', [(.4, 24.4)], 0)]),                                 # heard from under a roof
]
LOW = {'rain_concrete': 250, 'rain_pool': 120, 'rain_hard': 120, 'rain_steady': 120, 'rain_pour': 120}  # Hz: traffic and tape rumble under the rain goes; 60 for all others
have = {}


def sound(name):
    if name in have: return have[name]
    item, file = SOURCES[name]; p = KEEP / f'{name}.wav'
    if not p.exists():
        KEEP.mkdir(parents=True, exist_ok=True); print('download', item, file)
        p.write_bytes(urllib.request.urlopen(f'{SITE}/cors/{item}/{urllib.parse.quote(file)}', timeout=300).read())
    have[name] = R.band(R.load(p), LOW.get(name, 60), 18000)
    return have[name]


def join(a, stretches, blend):
    """The stretches one after another and round again, each end laid over the next start at equal power."""
    n = int(blend * R.RATE); t = np.linspace(0, np.pi / 2, n)[:, None]; out = []
    parts = [a[int(x * R.RATE):int(y * R.RATE)] for x, y in stretches]
    for i, p in enumerate(parts):
        before = parts[i - 1][-n:]; p = p[:-n].copy(); p[:n] = p[:n] * np.sin(t) + before * np.cos(t); out.append(p)
    return np.concatenate(out)


def steps(a):   # the steps of a walk: far enough apart, clear of the ends
    return [t for t in R.blows(a, .3, .55) if 1 < t < len(a) / R.RATE - 1]


def main():
    only = sys.argv[1:]   # names of loops: only those are cut
    count = {}
    if only: HITS.clear(); PIECES[:] = [p for p in PIECES if p[0][:-4] in only]; STRIKES[:] = [k for k in STRIKES if k[0] in only]; LOOPS[:] = [l for l in LOOPS if l[0] in only]
    for name, src, at, long in HITS:
        a = sound(src); at = at or steps(a)
        for i, s in enumerate(at):
            if count.get(name, 0) >= (8 if name == 'snow_step' else 99): break
            end = min(s + long, at[i + 1] - .02 if i + 1 < len(at) else 1e9)
            x = max(0, int((s - .04) * R.RATE)); y = np.abs(a[x:x + int(.2 * R.RATE), 0]); x += int(np.argmax(y > .25 * y.max()))
            n = count.get(name, 0); count[name] = n + 1
            R.save(f'{name}_{n:03d}', R.level(R.edges(a[max(0, x - 140):int(end * R.RATE)]), -15, .12))
    for name, ring, at, thud, under, gain, long in STRIKES:
        def blow(src, t):   # from the moment itself, to the sample
            a = sound(src); x = max(0, int((t - .04) * R.RATE)); y = np.abs(a[x:x + int(.2 * R.RATE), 0]); x += int(np.argmax(y > .25 * y.max())); return R.edges(a[max(0, x - 140):x + int(long * R.RATE)], last=.2)
        rms = lambda a: np.sqrt((a[:int(.12 * R.RATE)] ** 2).mean())
        for i, t in enumerate(at):
            a, b = blow(ring, t), blow(thud, under[i % len(under)]); R.save(f'{name}_{i:03d}', R.level(a + b * rms(a) / rms(b) * 10 ** (gain / 20), -13.5, .12))
    for name, src, x, y, i, o, loud in PIECES:
        a = sound(src)[int(x * R.RATE):int(y * R.RATE)]
        if name.startswith('chop_thud'):   # the game plays it as the trunk lands (the rush comes before): it starts just ahead of the blow
            w = int(.01 * R.RATE); e = np.sqrt(np.convolve(a[:, 0] ** 2, np.ones(w) / w, 'same')); a = a[max(0, int(np.argmax(e)) - int(.12 * R.RATE)):]; i = .05
        R.save(name, R.level(R.edges(a, i, o), loud))
    for name, loud, blend, layers in LOOPS:
        y = join(sound(layers[0][0]), layers[0][1], blend)
        for src, st, gain in layers[1:]:
            z = np.resize(join(sound(src), st, blend)[:, 0], len(y))[:, None]; y = y + z * 10 ** ((R.heard(y) - R.heard(z) + gain) / 20)
        y = y * 10 ** ((loud - R.heard(y)) / 20)
        R.save(name, y if np.abs(y).max() < .89 else R.level(y, 20 * np.log10(np.sqrt((y ** 2).mean()))))


def sources():
    use = {}
    for n, s, *_ in HITS: use.setdefault(s, []).append(n)
    for n, a, _, b, *_ in STRIKES: use.setdefault(a, []).append(n + '_000'); use.setdefault(b, []).append(n + '_000')
    for n, s, *_ in PIECES: use.setdefault(s, []).append(n)
    for n, _, _, L in LOOPS:
        for s, *_ in L: use.setdefault(s, []).append(n)
    for n, L in (('LoopDrill', ('builder', 'drum')), ('LoopCrusher', ('grinder', 'drum', 'stones')), ('LoopBelt', ('belt',))):   # drill_audio.py
        for s in L: use.setdefault(s, []).append(n)
    for s, (item, file) in SOURCES.items():
        names = sorted({n[:-4] if n[-4] == '_' and n[-3:].isdigit() else n for n in use[s]})
        print(f"  - {', '.join(names)}: \"{file.rsplit('/', 1)[-1][:-4]}\", {SITE}/details/{item}")


if __name__ == '__main__': sources() if sys.argv[1:] == ['sources'] else main()
