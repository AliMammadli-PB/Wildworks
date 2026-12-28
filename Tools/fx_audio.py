"""The small sounds of the hero and of his hands: cut from Art/audio/src/fx (made with ElevenLabs sound effects; drink_0 is a recording, see DRINK) into Art/audio/real/*.flac.
  python Tools/fx_audio.py          the sounds of things
  python Tools/fx_audio.py uke page   only the sounds whose names begin so
  python Tools/fx_audio.py voice    the hero's yawn and hum too: they are his voice, so only after the owner has heard them. Without them he is silent
One line: name in the game, source, from and to in seconds (0: to the end), lowest band kept (Hz), loudness in dB (RMS of what is loud in it)."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import real_audio as r

SRC = r.ART / 'src/fx'
CUTS = [
    *[(f'hands_rub_{i:03d}', f'hands_{k}', 0, 0, 120, -22) for i, k in enumerate((1, 2, 3))],
    *[(f'sit_{i:03d}', f'sit_{k}', 0, 0, 60, -21) for i, k in enumerate((0, 2, 3))],
    ('tool_touch_000', 'tool_0', .05, 2.1, 70, -21), ('tool_touch_001', 'tool_1', 0, 1.45, 70, -21),
    ('tool_touch_002', 'tool_2', 0, 1.6, 70, -21), ('tool_touch_003', 'tool_3', 0, 1.5, 70, -21),
    *[(f'needle_fall_{i:03d}', f'needles_{i}', 0, 0, 120, -22) for i in range(4)],
    # one bite each: a meal plays three of them, .65 s apart (GXBiteAt in GenesisMeal.cpp)
    ('eat_000', 'eat_0', .1, .6, 80, -20), ('eat_001', 'eat_1', .52, 1.02, 80, -20), ('eat_002', 'eat_3', 0, .5, 80, -20),
    ('build_set_000', 'build_0', .1, .9, 50, -18), ('build_set_001', 'build_0', 1.75, 2.6, 50, -18), ('build_set_002', 'build_1', .3, 1., 50, -18),
    ('build_set_003', 'build_1', 2.35, 3., 50, -18), ('build_set_004', 'build_2', 1.5, 2.4, 50, -18),
    ('door_creak_000', 'door_0', .1, 1., 60, -21), ('door_creak_001', 'door_0', 2.1, 3., 60, -21),
    ('door_shut_000', 'door_0', 3.6, 4.6, 45, -18), ('door_shut_001', 'door_1', 0, 0, 45, -18), ('door_shut_002', 'door_2', 0, 0, 45, -18),
    *[(f'hide_hit_{i:03d}', f'flesh_{i}', 0, .6, 45, -18) for i in range(3)],
    # what the hero's home and his evenings ask for (GenesisHome.cpp, GenesisCards.cpp)
    *[(f'blow_{i:03d}', f'blow_{i}', 0, .7, 90, -23) for i in range(3)],
    *[(f'match_{i:03d}', f'match_{i}', 0, 1.02, 120, -23) for i in range(3)],
    *[(f'board_{i:03d}', f'board_{i}', 0, 0, 60, -21) for i in range(4)],
    *[(f'broom_{i:03d}', f'broom_{i}', .06, .86, 120, -24) for i in range(3)],
    *[(f'card_flip_{i:03d}', f'cardflip_{i}', 0, 0, 120, -21) for i in range(4)],
    *[(f'card_mix_{i:03d}', f'cardmix_{i}', .1, 0, 120, -22) for i in range(3)],
    *[(f'card_put_{i:03d}', f'cardput_{i}', 0, 0, 100, -20) for i in range(4)],
    ('clock_chime_000', 'chime_0', .45, 0, 60, -21),
    ('clock_tick_000', 'tick_0', 1., 1.35, 120, -19), ('clock_tick_001', 'tick_0', 2., 2.35, 120, -19),
    *[(f'cloth_{i:03d}', f'cloth_{i}', .2, 0, 150, -25) for i in range(3)],
    *[(f'dart_{i:03d}', f'dart_{i}', 0, 0, 60, -17) for i in range(3)],
    *[(f'page_{i:03d}', f'page_{i}', 0, 0, 120, -23) for i in range(3)],
    ('rocker_000', 'rocker_0', .16, .56, 70, -22), ('rocker_001', 'rocker_0', .66, .98, 70, -22),
    ('rocker_002', 'rocker_1', .62, 1., 70, -22), ('rocker_003', 'rocker_2', .12, .44, 70, -22),
    *[(f'shells_{i:03d}', f'shells_{i}', 0, 0, 120, -21) for i in range(3)],
    *[(f'wheel_{i:03d}', f'spin_{i}', 0, 0, 90, -24) for i in range(2)],
    # one footfall each: a take holds several
    ('carpet_000', 'carpet_0', .5, .95, 45, -31), ('carpet_001', 'carpet_0', 1.27, 1.7, 45, -31), ('carpet_002', 'carpet_0', 2.27, 2.7, 45, -31),
    ('carpet_003', 'carpet_1', .92, 1.3, 45, -31), ('carpet_004', 'carpet_1', 1.62, 2., 45, -31), ('carpet_005', 'carpet_2', 2.32, 2.75, 45, -31),
    ('carpet_006', 'carpet_3', 1.42, 1.9, 45, -31), ('carpet_007', 'carpet_3', 2.17, 2.65, 45, -31),
    # the story: the grating in the cellar, the cloth he cuts, the boat
    ('gate_open_000', 'gate_0', .3, 0, 45, -18), ('gate_shut_000', 'gate_1', .2, 0, 45, -18),
    ('cut_cloth_000', 'cut_0', .06, 0, 90, -20), ('cut_cloth_001', 'cut_1', .2, 0, 90, -20), ('cut_cloth_002', 'cut_2', .2, 0, 90, -20),
    ('boat_push_000', 'boat_0', 0, 0, 60, -20),
    *[(f'boat_oar_{i:03d}', f'oar_{i}', 0, 0, 80, -22) for i in range(3)],
    ('tea_pour_000', 'tea_0', .16, 2.4, 120, -23),
]
VOICE = [
    *[(f'yawn_{i:03d}', f'yawn_{i}', 0, 0, 80, -20) for i in range(4)],
    *[(f'hum_{i:03d}', f'hum_{i}', 0, 0, 80, -21) for i in range(4)],
]

def put(name, a, low, db):
    a = r.band(a, low, 16000)
    e = r.loudness(a); on = np.flatnonzero(e > .03 * e.max())   # silence before and after goes
    a = a[max(0, on[0] - 1) * 480:(on[-1] + 4) * 480]
    e = r.loudness(a, 50); loud = np.sqrt((e[e > .25 * e.max()] ** 2).mean())
    a = a * 10 ** (db / 20) / loud
    a *= min(1, .84 / np.abs(a).max())
    r.save(name, r.edges(a, .004, min(.15, len(a) / r.RATE / 4)))


# One recorded mouthful of .57 s, the swallow at .24: https://freesound.org/people/Breviceps/sounds/445970/, "Drink / Drinking liquid", Breviceps, CC0 1.0.
# Three drinks out of it, each a row of (from, to, pitch, silence after): the drinks stand for one and the same act, so one mouth is right.
DRINK = {'drink_000': [(0, 0, 1, 0)], 'drink_001': [(0, 0, .93, .12), (.24, 0, .88, 0)], 'drink_002': [(.24, 0, 1.06, .1), (0, 0, .98, 0)]}


def drink():
    a = r.load(SRC / 'drink_0.flac')
    def sip(a0, a1, pitch, rest):
        b = r.edges(a[int(a0 * r.RATE):int(a1 * r.RATE) if a1 else None], .006, .05)[:, 0]
        b = np.interp(np.arange(0, len(b) - 1, pitch), np.arange(len(b)), b)   # nothing in it lies over 2 kHz: no more than this is needed
        return np.concatenate([b, np.zeros(int(rest * r.RATE))])[:, None]
    for name, sips in DRINK.items(): put(name, np.concatenate([sip(*s) for s in sips]), 60, -20)


# One strum of uke_1 (C major) said again on other frets, as a hand slides a chord along the neck: (second, half tones up, how strong).
UKE = {'uke_001': [(0, 0, 1), (.8, 5, .8), (1.6, 7, .85), (2.4, 0, 1)],
       'uke_002': [(0, 0, 1), (.42, 0, .6), (.63, 0, .7), (1.05, 5, .9), (1.47, 5, .6), (1.68, 7, .8), (2.1, 0, 1)]}


def ukulele():
    one = r.load(SRC / 'uke_1.mp3')[:, 0]; n = int(4.4 * r.RATE)
    for name, strums in UKE.items():
        a = np.zeros(n)
        for k, (at, up, strong) in enumerate(strums):
            b = np.interp(np.arange(0, len(one) - 1, 2 ** (up / 12)), np.arange(len(one)), one)
            i = int(at * r.RATE); end = strums[k + 1][0] if k + 1 < len(strums) else 9   # the next strum stops the strings
            b = b[:min(n - i, int((end - at + .03) * r.RATE))].copy(); o = min(len(b), int(.03 * r.RATE)); b[-o:] *= np.linspace(1, 0, o)
            a[i:i + len(b)] += strong * b
        put(name, a[:, None], 90, -22)
    put('uke_000', r.load(SRC / 'uke_0.mp3'), 90, -22)


def main():
    only = tuple(a for a in sys.argv[1:] if a != 'voice')
    for name, src, a0, a1, low, db in CUTS + (VOICE if 'voice' in sys.argv else []):
        if only and not name.startswith(only): continue
        a = r.load(SRC / f'{src}.mp3')
        put(name, a[int(a0 * r.RATE):int(a1 * r.RATE) if a1 else None], low, db)
    if not only or 'drink' in only: drink()
    if not only or 'uke' in only: ukulele()


if __name__ == '__main__': main()
