"""Nigar and Cavidan in the boat that comes for him at the end of the story, in their bodies of the rooms: writes Content/Genesis/Stages/boat.reel and boat.json (AGXGuest in GenesisRoom.cpp, LampTick in GenesisSea.cpp).
  python3 Tools/boat_acts.py            then Tools/drape.py boat, for her scarf and what is tied behind her head
How they sit, look and wave is Art/blender/afloat.py; here it is put on the new bodies, thirty pictures a second, with their eyes and faces. Their origin is the boat's: X to the bow, Z up, the waterline at 0.
Sail_Loop 8 s under way; Shore 1.6 s, they turn to the land on their right; Shore_Loop 10 s: he waves and laughs, she nods."""
import json, math, re, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / 'Tools')); import reel
FPS, SAIL, TURN, END = 30, 8., 9.6, 19.6; AT = ROOT / 'Content/Genesis/Stages'
src = (ROOT / 'Art/blender/afloat.py').read_text(encoding='utf-8'); 
REST = {'(-134, -35, 58 + .4 * b)': '(-136, -48, 67 + .4 * b)', '(108, 22, 59 + .4 * b), (104, 10, 58 + .4 * b)': '(97, 23, 68 + .4 * b), (98, 22, 68.5 + .4 * b)', '(104, -34, 57 + .4 * b)': '(98, -14, 57.3 + .4 * b)', 'mix((.9, .1, -.35)': 'mix((.97, .02, .1)',
    "b), (-.5, -1, -.3)); p.hand('r'": "b), (-.4, -.5, -.9)); p.hand('r'", "s), (-.5, 1, -.3)); p.hand('l'": "s), (-.4, .5, -.9)); p.hand('l'", 'mix((-.5, -1, -.4), ': 'mix((-.4, -.5, -.9), ',
    '(-170, 14 + 1.2 * math.sin(2 * math.pi * t / 8) * (1 - s), 69), (-.7, .7, -.7)': '(-170.67, -1.55, 67.1), (-1, .2, -.35)', '(.12, -.8, -.45), (-.2, -.4, -1), 42': '(.74, .6, -.3), (.2, .25, -.95), 48',   # the elbow behind her, the handle across the palm
    '(-119, -6, 17)': '(-119, -18, 17)', '(-114, -33, 17)': '(-114, -42, 17)',
    'bump(u, .9, 4.4, .8)': 'bump(u, .7, 4.6, 1.2)',   # the arm goes up without haste
    '(152, -9, 31), (0, -.25, 1)': '(122, -16, 17), (.4, -.35, 1)', "p.head('foot_r') + Vector((.55, -.18, .8))": "p.head('foot_r') + Vector((.9, -.15, -.42))",   # both feet on the boards: his foot is well again
    "p.lean('spine_01', 9 - .6 * b, look=-10 * s)": "p.lean('spine_01', 14 - .6 * b, look=-10 * s)", 'Vector((-8, -14, 44))': 'Vector((2, -20, 36))',   # he bends forward from the hips, and does not wave above his head
    "p.lean('Head', -9 + 9 * nod, side=4 * s": "p.lean('Head', -11 - 14 * s + 9 * nod, side=4 * s", "p.lean('Head', -10 - 5 * laugh": "p.lean('Head', -21 - 4 * s - 5 * laugh", '50 * s': '27 * s'}   # hands on knees and a thigh: these bodies' are elsewhere
for a, b in REST.items(): assert a in src, a; src = src.replace(a, b)
src = re.sub(r'look=-(\d+) \* s', lambda m: f'look=-{int(m[1]) * .35:.2f} * s', src)   # who waits stands a little to the right of the bow (GXLanding, GenesisSea.cpp), not beside the boat
A = {'__file__': str(ROOT / 'Art/blender/afloat.py'), '__name__': 'afloat'}; exec(compile(src, 'afloat.py', 'exec'), A); ease, bump = A['ease'], A['bump']

GRIP = json.loads((ROOT / 'Tools/grips/sukan.json').read_text())

class Sitter(A['Puppet']):
    def __init__(p, body, place, turn=0.):
        p.names, up, rest = reel.bones(ROOT / f'Art/genesis/room/{body}.glb'); p.ups = up; p.up = {n: p.names[u] if u >= 0 else None for n, u in zip(p.names, up)}; p.rest0 = rest
        p.rest = {n: Matrix((reel.CONV.T @ m).tolist()) for n, m in zip(p.names, rest)}; hip = (p.rest['thigh_l'].translation.z + p.rest['thigh_r'].translation.z) / 2 * 100
        p.to = Matrix.Translation(Vector((place[0], place[1], place[2] - hip)) / 100) @ Matrix.Rotation(math.radians(turn + 90), 4, 'Z'); p.kids = {n: [m for m in p.names if p.under(m, n)] for n in p.names}
    def reach(p, a, b, c, to, side):   # a shoulder sinks when its hand lies low, and rises with a hand that waves
        if a.startswith('upperarm'):
            k = f'clavicle_{a[-1]}'; h, d = p.head(k), p.head(a) - p.head(k); low = max(-.3, min(1, (p.head(a).z * 100 - to[2]) / 25)); p.aim(k, a, h + d - Vector((0, 0, d.length * math.tan(math.radians(12 * low)))))
        super().reach(a, b, c, to, side)
    def grip(p):   # her left hand round the motor's handle: every finger closed until it touches (Tools/grips/sukan.json: the hand in the boat, each finger in its parent; metres, Y up)
        p.M['hand_l'] = Matrix((reel.CONV.T @ np.array(GRIP['hand_l'])).tolist())
        for n in p.names:
            if n in GRIP and n != 'hand_l': p.M[n] = p.M[p.up[n]] @ Matrix(GRIP[n])
    def now(p): return np.array([np.array(p.M[n]) for n in p.names])

def blinks(t, long, first):   # every three to five seconds, a seventh of a second
    out, at, k = np.zeros(len(t)), first, 0
    while at < long - .4: out = np.maximum(out, np.clip(1 - np.abs(t - at) / .11, 0, 1)); at += (3.1, 4.4, 2.6, 3.7)[k % 4]; k += 1
    return out
def faces(who, t, long, act):
    z = np.zeros(len(t)); s = {k: z.copy() for k in ('smileL', 'smileR', 'cheekL', 'cheekR', 'squintL', 'squintR', 'blinkL', 'blinkR', 'jaw')}; land = act.startswith('Shore')
    low = {'Nigar': .16, 'Rauf': .14}[who]; high = {'Nigar': .42, 'Rauf': .55}[who]; w = np.full(len(t), low if not land else high) if act != 'Shore' else np.array([low + (high - low) * ease(x / long) for x in t])
    for k in 'LR': s[f'smile{k}'] = w * (1. if k == 'L' else .92); s[f'cheek{k}'] = np.clip(w - .2, 0, 1) * 1.1; s[f'squint{k}'] = .12 + np.clip(w - .2, 0, 1) * .5; s[f'blink{k}'] = blinks(t, long, 1.3 if who == 'Nigar' else 2.2)
    if who == 'Rauf' and act == 'Shore_Loop': s['jaw'] = np.array([.16 * bump(x, 6.2, 7.6, .4) for x in t])
    return s

out = {}
for body, who, place in (('NigarHere', 'nigar', (-160, -34, 22 + 9)), ('RaufHere', 'rauf', (78, 2, 26 + 9))):
    p = Sitter(body, place); acts = {}
    for act, a, b in (('Sail_Loop', 0., SAIL), ('Shore', SAIL, TURN), ('Shore_Loop', TURN, END)):
        n = round((b - a) * FPS) + 1; G = []
        for f in range(n): p.reset(); A[who](p, a + f / FPS if act != 'Sail_Loop' or f < n - 1 else 0.); who == 'nigar' and p.grip(); G.append(p.now())
        G = reel.CONV @ np.array(G); T, Q = reel.locals_(G, p.ups); t = np.arange(n) / FPS; acts[act] = (T, Q, np.ones(T.shape[:2]), faces({'nigar': 'Nigar', 'rauf': 'Rauf'}[who], t, b - a, act))
    T0, Q0 = reel.locals_(p.rest0[None], p.ups); out[body] = (p.names, (T0[0], Q0[0]), acts)
print(reel.write(AT / 'boat.reel', out), 'bytes')
ALL = ['Sail_Loop', 'Shore', 'Shore_Loop']
(AT / 'boat.json').write_text(json.dumps({'ev': 0, 'white': 6500, 'lens': 70, 'clock': 0, 'night': False, 'worn': [['RaufHair', 'RaufHere', ALL], ['RaufNape', 'RaufHere', ALL]], 'seat': [0, 0, 0, 0], 'puts': [], 'lamps': [], 'cues': []}, indent=1) + '\n', encoding='utf-8')
