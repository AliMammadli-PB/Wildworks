"""The small sounds of the hero and of his hands: cut from Art/audio/src/fx (made with ElevenLabs sound effects; drink_0 is a recording, see DRINK) into Art/audio/real/*.flac.
  python Tools/fx_audio.py          the sounds of things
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


def main():
    for name, src, a0, a1, low, db in CUTS + (VOICE if 'voice' in sys.argv else []):
        a = r.load(SRC / f'{src}.mp3')
        put(name, a[int(a0 * r.RATE):int(a1 * r.RATE) if a1 else None], low, db)
    drink()


if __name__ == '__main__': main()
