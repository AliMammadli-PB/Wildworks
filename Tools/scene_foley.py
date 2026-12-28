"""What hands and feet do in the opening scene (Coast 4): cut from CC0 recordings in Art/audio/src/foley (where each is from: SOURCES.md there)
and laid together into Art/audio/real/*.flac, one channel, 48 kHz. Tools/real_import.py then brings them to /Game/Audio.
  python Tools/scene_foley.py            all of them
  python Tools/scene_foley.py tea bowl   only those whose names begin so
A layer: (source, from, to, speed, starts at, how loud, lowest Hz kept). Every layer is brought to the same peak before its loudness counts."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import real_audio as r
from fx_audio import put

SRC, NOX = r.ART / 'src/foley', r.ART / 'nox'
SOUNDS = {   # name: (loudness dB, layers)
    # a boot on boards, slow and light, and the wet sole that leaves the wood after it
    'step_wetwood_000': (-27, [('nox_wood_walk_000.wav', 0, 0, 1.06, 0, 1, 60), ('nox_water_walk_005.wav', .02, .4, 1, .02, .5, 700)]),
    'step_wetwood_001': (-27, [('nox_wood_walk_001.wav', 0, 0, 1.04, 0, 1, 60), ('nox_mud_walk_003.wav', 0, .4, 1.1, .01, .5, 600)]),
    'step_wetwood_002': (-27, [('nox_wood_walk_005.wav', 0, 0, 1.08, 0, 1, 60), ('nox_water_walk_007.wav', .02, .4, .96, .02, .5, 700)]),
    'step_wetwood_003': (-27, [('nox_wood_walk_003.wav', 0, 0, 1.05, 0, 1, 60), ('nox_mud_walk_001.wav', 0, .4, 1.1, .01, .5, 600)]),
    'door_latch_000': (-22, [('kenney_metalLatch.ogg', 0, 0, .7, 0, 1, 90), ('kenney_metalLatch.ogg', .02, 0, .52, .16, .45, 90)]),
    # the boards let go of the frame, then the hinge
    'door_plank_000': (-22, [('kenney_doorOpen_2.ogg', .15, 0, .95, 0, 1, 60), ('creak_219499.mp3', .2, .92, .62, .16, .5, 120)]),
    'door_shut2_000': (-22, [('kenney_doorClose_4.ogg', 0, 0, .9, 0, 1, 50), ('kenney_metalLatch.ogg', 0, 0, .7, .42, .4, 90)]),
    'kettle_put_000': (-21, [('kenney_impactWood_medium_002.ogg', 0, 0, .85, 0, 1, 60), ('kenney_impactTin_medium_001.ogg', 0, 0, .8, .004, .6, 120), ('kenney_metalPot1.ogg', .63, 1.05, 1, .05, .14, 200)]),
    'kettle_lift_000': (-27, [('kenney_metalPot2.ogg', .08, 0, .9, 0, 1, 150), ('kenney_impactWood_medium_002.ogg', 0, 0, 1.2, .1, .3, 80)]),
    # the stream, cut short, and the last drop
    'tea_pour_000': (-24, [('tea_22890.mp3', .7, 2.95, 1.04, 0, 1, 150), ('drops_351623.mp3', 3.16, 3.46, 1, 2.36, .8, 200)]),
    'tea_stir_000': (-25, [('stir_181716.mp3', 1.08, 3.02, 1, 0, 1, 300)]),
    'glass_tap_000': (-23, [('stir_181716.mp3', 2.54, 3.0, 1, 0, 1, 300)]),
    'glass_put_000': (-22, [('glass_471914.mp3', .97, 1.5, 1, 0, 1, 80), ('saucer_206171.mp3', .3, .62, 1, .015, .3, 400)]),
    'glass_put_001': (-22, [('glass_471914.mp3', 2.97, 3.6, .97, 0, 1, 80), ('saucer_206171.mp3', 1.21, 1.56, 1, .02, .28, 400)]),
    'cloth_move_000': (-28, [('kenney_cloth1.ogg', 0, 0, .9, 0, 1, 180)]),
    'cloth_move_001': (-28, [('kenney_cloth2.ogg', 0, 0, .85, 0, 1, 180)]),
    'bowl_drop_000': (-25, [('drops_351623.mp3', 2.65, 2.95, 1, 0, 1, 200), ('bowl', 0, 0, 1, .006, .3, 200)]),
    'bowl_drop_001': (-25, [('drops_351623.mp3', 3.16, 3.46, 1, 0, 1, 200), ('bowl', 0, 0, 1.05, .006, .24, 200)]),
    'bowl_drop_002': (-25, [('drops_351623.mp3', 5.05, 5.22, .94, 0, 1, 200), ('bowl', 0, 0, .97, .006, .34, 200)]),
}


def bowl():   # an enamel bowl half full answers a drop: our own sines, no recording (the same bowl as Signal_drop in signal_audio.py)
    t = np.arange(int(.5 * r.RATE)) / r.RATE
    return sum(a * np.exp(-t / d) * np.sin(2 * np.pi * f * t + p) for f, a, d, p in ((742, .5, .11, 0), (1571, .3, .16, 1), (2660, .2, .1, 2)))[:, None]


def layer(src, a0, a1, speed, low):
    a = bowl() if src == 'bowl' else r.load((NOX if src.startswith('nox') else SRC) / src)
    a = r.edges(a[int(a0 * r.RATE):int(a1 * r.RATE) if a1 else None], .002, .04)[:, 0]
    a = np.interp(np.arange(0, len(a) - 1, speed), np.arange(len(a)), a)
    a = r.band(a[:, None], low, 16000)
    return a / np.abs(a).max()


def main():
    for name, (db, layers) in SOUNDS.items():
        if sys.argv[1:] and not name.startswith(tuple(sys.argv[1:])): continue
        parts = [(int(at * r.RATE), loud * layer(src, a0, a1, speed, low)) for src, a0, a1, speed, at, loud, low in layers]
        out = np.zeros((max(i + len(a) for i, a in parts), 1))
        for i, a in parts: out[i:i + len(a)] += a
        put(name, out, 45, db, .006)


if __name__ == '__main__': main()
