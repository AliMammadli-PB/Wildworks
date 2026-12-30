"""The opening as it is played (Ali, 30 December): he sits at the radio and looks where he likes, Nigar comes in whether he looks or not, the clock jumps to 23:16, the radio hisses, and his hand goes to it.
Cut out of what was moved for the film: Coast 4's own acts and the hand on the radio of scene 2, into acts of their own in Content/Genesis/Stages/otaq.reel, beside the others. Run it after room_acts.py or when scene 2 has changed, then room_set.py.
  Sit_Loop, Come, Hour, Calls_Loop   the eyes are the player's: they stand still in the act, and the mouse turns them. <act>_Side: the same moment with his body turned to the door; the game mixes the two by how far he has looked round
  Reach, Back                        he leads: the hand to the knob, then his eyes to Nigar, where the film goes on
  python3 Tools/live_acts.py"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); import reel
ROOT = Path(__file__).resolve().parents[1]; AT = ROOT / 'Content/Genesis/Stages'; FPS = 30
HIS = ('EliHere', 'EliShade'); FREE = ('Sit_Loop', 'Come', 'Hour', 'Calls_Loop'); LEADS = ('Reach', 'Back'); MINE = (*FREE, *LEADS, *(f'{a}_Side' for a in FREE))
RADIO = (-.10, .56, .76)   # as in scene 2, so that the hand of there finds the knob here (room_set.py puts it there)
A, two = reel.read(AT / 'otaq.reel'), reel.read(AT / 's2.reel')
for b, (names, rest, acts) in A.items(): [acts.pop(a, None) for a in MINE if b not in ('NigarScarf', 'NigarHair')]   # what hangs on her comes after this (Tools/drape.py otaq): it is as old as her last movements
soft = lambda x: (lambda u: u * u * (3 - 2 * u))(np.clip(np.asarray(x, float), 0, 1))
def mix(p, q, w):   # two clips picture by picture: w of the second
    w = np.broadcast_to(np.asarray(w, float), (len(p[0]),)); d = np.where((p[1] * q[1]).sum(-1, keepdims=True) < 0, -1., 1.); Q = p[1] * (1 - w[:, None, None]) + q[1] * d * w[:, None, None]
    c = {k: p[3].get(k, np.zeros(len(w))) * (1 - w) + q[3].get(k, np.zeros(len(w))) * w for k in {**p[3], **q[3]}}
    return p[0] * (1 - w[:, None, None]) + q[0] * w[:, None, None], Q / np.linalg.norm(Q, axis=-1, keepdims=True), p[2] * (1 - w[:, None]) + q[2] * w[:, None], c
def take(clip, sec):   # a clip at these seconds of its own, broken pictures too
    T, Q, S, c = clip; x = np.clip(np.asarray(sec, float) * FPS, 0, len(T) - 1); i = np.floor(x).astype(int); j = np.minimum(i + 1, len(T) - 1); t = x - i; at = lambda k: (T[k], Q[k], S[k], {n: np.asarray(v)[k] for n, v in c.items()}); return mix(at(i), at(j), t)
def turns(clip, t): return take(clip, np.mod(t, (len(clip[0]) - 1) / FPS))   # one that goes round
clock = lambda long: np.arange(round(long * FPS) + 1) / FPS

# ---- his eyes, in the room's metres as Blender has them (X to the door, Y to the window); the reel is in centimetres with Y the other way
E = {b: A['Things'][0].index(b) for b in ('eye', 'eyeto', 'eyeup')}
def eyes(clip, where, yaw, pitch):   # stand there and look that way, in degrees: 90 is the window, 0 the door
    T = np.array(clip[0], float); n = len(T); y, p = (np.radians(np.broadcast_to(np.asarray(v, float), (n,))) for v in (yaw, pitch)); to = np.stack([np.cos(p) * np.cos(y), np.cos(p) * np.sin(y), np.sin(p)], 1); up = np.stack([-np.sin(p) * np.cos(y), -np.sin(p) * np.sin(y), np.cos(p)], 1)
    for b, v in (('eye', where), ('eyeto', where + to), ('eyeup', where + up)): T[:, E[b]] = v * [100, -100, 100]
    return T, *clip[1:]
def seat(things, e): return things[0][:, e['eye']] * [.01, -.01, .01]
def looks(things, e): d = (things[0][:, e['eyeto']] - things[0][:, e['eye']]) * [.01, -.01, .01]; return np.degrees(np.unwrap(np.arctan2(d[:, 1], d[:, 0]))), np.degrees(np.arcsin(np.clip(d[:, 2] / np.linalg.norm(d, axis=1), -1, 1)))
def towards(frm, at): d = np.asarray(at) - frm; return np.degrees(np.arctan2(d[..., 1], d[..., 0])), np.degrees(np.arcsin(d[..., 2] / np.linalg.norm(d, axis=-1)))
YAW, PITCH = 63., -13.   # the radio under his eyes, the wall clock over it, the window behind both
breath = lambda t, long: (.22 * np.sin(2 * np.pi * t / long), .16 * np.sin(4 * np.pi * t / long + 1))

# ---- the lamps: all that burns by the generator goes with these (their numbers: otaq.json)
CURRENT = [f'_lamp{i}' for i in (0, 1, 6, 8, 9, 10)] + ['_glow_bulb', '_glow_hanging_industrial_lamp', '_glow_industrial_wall_lamp', '_glow_led', '_lamp3']; DIAL, GREEN = '_lamp4', ('_lamp7', '_glow_rlamp')   # its green lamp only glimmers until somebody calls: he switches on what waits, not what is on already
def lit(clip, power, dial): T, Q, S, c = clip; n = len(T); d = np.broadcast_to(np.asarray(dial, float), (n,)); return T, Q, S, {**c, **{k: np.broadcast_to(np.asarray(power, float), (n,)).copy() for k in CURRENT}, DIAL: d.copy(), GREEN[0]: .05 + .95 * d, GREEN[1]: .012 + .988 * d}   # the bulb itself shows long before it lights anything

# ---- her head goes to what hisses, and back to him: the reel's own space (centimetres, Y the other way), the turn shared by neck, head and eyes
NAMES, UP = A['NigarHere'][0], reel.bones(ROOT / 'Art/genesis/room/NigarHere.glb')[1]; NECK, HEAD = NAMES.index('neck_01'), NAMES.index('Head')
def times(a, b): x, y, z, w = np.moveaxis(a, -1, 0); X, Y, Z, W = np.moveaxis(b, -1, 0); return np.stack([w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W, w * W - x * X - y * Y - z * Z], -1)
def back(q): return q * [-1, -1, -1, 1]
def about(axis, deg): h = np.radians(np.asarray(deg, float)) / 2; axis = np.broadcast_to(axis, h.shape + (3,)); return np.concatenate([axis * np.sin(h)[..., None], np.cos(h)[..., None]], -1)
def turn(q, v): p = np.concatenate([v, np.zeros(v.shape[:-1] + (1,))], -1); return times(times(q, p), back(q))[..., :3]
def stands(clip, bone):   # where a bone is in the room, and how it is turned
    chain = [bone]
    while UP[chain[0]] >= 0: chain.insert(0, UP[chain[0]])
    q, p = clip[1][:, chain[0]], clip[0][:, chain[0]]
    for b in chain[1:]: p = p + turn(q, clip[0][:, b]); q = times(q, clip[1][:, b])
    return q, p
def glance(clip, him, w):   # w: 0 she looks at him (his eyes: him, in the room's metres), 1 at the radio
    T, Q, S, c = clip; Q = np.array(Q, float); n = len(Q); w = np.broadcast_to(np.asarray(w, float), (n,)); _, p = stands(clip, HEAD); p = p + [0, 0, 9]; d1, d2 = (np.asarray(at) * [100, -100, 100] - p for at in (him, (RADIO[0], RADIO[1], RADIO[2] + .12)))
    yaw = lambda d: np.degrees(np.arctan2(d[:, 1], d[:, 0])); lean = lambda d: np.degrees(np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1]))); goes = (yaw(d2) - yaw(d1) + 180) % 360 - 180; dips = lean(d2) - lean(d1)
    for bone, a, b in ((NECK, .28, .22), (HEAD, .47, .40)):   # what is left the eyes do
        q, _ = stands((T, Q, S, c), bone); u, _ = stands((T, Q, S, c), UP[bone]); y = np.radians(yaw(d1) + goes * w * a); side = np.stack([np.sin(y), -np.cos(y), 0 * y], -1); r = times(about(side, dips * w * b), about(np.array([0., 0., 1.]), goes * w * a)); Q[:, bone] = times(back(u), times(r, q))
    c = dict(c); ahead = np.r_[w[3:], w[-1:], w[-1:], w[-1:]]   # the eyes go before the head
    side = goes * (ahead - .75 * w) / LOOK[0]; c['lookR' if goes.mean() > 0 else 'lookL'] = np.clip(c.get('lookR' if goes.mean() > 0 else 'lookL', np.zeros(n)) + np.abs(side) * (np.sign(side) == np.sign(goes)), 0, 1); c['lookD'] = np.clip(c.get('lookD', np.zeros(n)) - dips * (ahead - .62 * w) / LOOK[1], 0, 1)
    quick = np.abs(np.gradient(w)) * FPS; shut = np.clip(quick / max(1.2, quick.max() * .9), 0, 1) ** 3 * (.75 if quick.max() > .3 else 0)   # and one blinks when one looks elsewhere
    for k in ('blinkL', 'blinkR'): c[k] = np.maximum(c.get(k, np.zeros(n)), shut)
    return T, Q, S, c
LOOK = 28., 22.   # degrees that a whole look is, to the side and down (face_v8.py of the design)
film = {b: A[b][2] for b in A}; hand = {'EliHere': two['EliHere'][2]}; hand['EliShade'] = hand['EliHere']; E2 = {b: two['Things'][0].index(b) for b in E}
out = {b: {} for b in A}
def turned(t):   # his body as it follows her in the film: from when he has turned round, and without the moment in which he looks at the radio
    late = soft((t - 6.2) / 1.4); return lambda clip: mix(take(clip, np.clip(t, 1.3, 6.2)), take(clip, np.maximum(t, 9.1)), late)
def scene(act, t, hers, things, side, power=1., dial=0., phase=0.):   # one that leaves the eyes to the player
    long = t[-1] if act.endswith('_Loop') else 6.; a, b = breath(t, long)
    for w in HIS: out[w][act] = turns(film[w]['Alone_Loop'], t + phase); out[w][f'{act}_Side'] = side(film[w])
    if hers: out['NigarHere'][act] = hers
    calm = seat(turns(film['Things']['Alone_Loop'], t + phase), E); there = seat(side(film['Things']), E); its = lit(things, power, dial); out['Things'][act] = eyes(its, calm, YAW + a, PITCH + b); out['Things'][f'{act}_Side'] = eyes(its, there, YAW + a, PITCH + b)

t = clock(6.); scene('Sit_Loop', t, None, turns(film['Things']['Alone_Loop'], t), lambda f: turns(f['Here_Loop'], t * 5 / 6))
t = clock(9.); fall = 1 - soft((t - 8.72) / .22) * (1 - .35 * np.exp(-((t - 8.9) / .03) ** 2)); body = turned(t); scene('Come', t, take(film['NigarHere']['Enter'], t), take(film['Things']['Enter'], t), lambda f: body(f['Enter']), fall)
rises = lambda t: np.interp(t, (0, .22, .27, .33, .40, .52, .60, .68, .9, 1.4), (0, 0, .55, .12, .05, .7, .35, .85, .92, 1)); warm = lambda t: np.interp(t, (0, .5, .56, .7, .8, 1.2), (0, 0, .35, .1, .4, .3)) * (1 + .25 * np.sin(t * 31) * np.sin(t * 7.3))
HIM = (-.33, .03, 1.27)   # between where his eyes are when he looks ahead and when he looks at her
t = clock(2.4); scene('Hour', t, glance(take(film['NigarHere']['Here_Loop'], t), HIM, soft((t - .42) / .5)), take(film['Things']['Here_Loop'], t), lambda f: turns(f['Here_Loop'], t), rises(t), warm(t), 9.)
t = clock(10.); scene('Calls_Loop', t, glance(turns(film['NigarHere']['Here_Loop'], t + 2.4), HIM, 1 - soft((t - 1.3) / .7) + soft((t - 7.4) / .8)), turns(film['Things']['Here_Loop'], t), lambda f: turns(f['Here_Loop'], t + 2.4), 1., .3 + .06 * np.sin(2 * np.pi * t / 2.5) * np.sin(2 * np.pi * t / .4), 0.)
# the hand: out of scene 2, where he answers Javidan. Its finger is on the knob from ON to OFF, then it lies on the table again
ON, OFF, LONG = 1.47, 2.75, 4.6; t = clock(LONG); goes = np.minimum(5. + t, 6.47); then = np.interp(t, (ON, OFF - .35, OFF, LONG), (0, 1., 2.85, 2.85 + LONG - OFF)); on, away = soft(t / .55), soft((t - OFF - .15) / 1.15)
def reach(call, answer): return mix(take(call, goes), take(answer, then), soft((t - ON + .12) / .24))
for w in HIS: calm = turns(film[w]['Alone_Loop'], t); out[w]['Reach'] = mix(mix(calm, reach(hand[w]['Call'], hand[w]['Answer']), on), calm, away)
e = seat(turns(film['Things']['Alone_Loop'], t), E); far = np.stack([np.interp(goes, np.arange(len(v)) / FPS, v) for v in seat(two['Things'][2]['Call'], E2).T], 1); s = soft((t - ON + .12) / .24)[:, None]; far = far * (1 - s) + np.stack([np.interp(then, np.arange(len(v)) / FPS, v) for v in seat(two['Things'][2]['Answer'], E2).T], 1) * s
w = (on * (1 - away))[:, None]; e = e * (1 - w) + far * w; y, p = towards(e, (RADIO[0] + .02, RADIO[1] - .05, RADIO[2] + .10)); g = soft(t / .8) * (1 - soft((t - OFF - .1) / 1.2)); a, b = breath(t, 6.)
out['NigarHere']['Reach'] = glance(turns(film['NigarHere']['Here_Loop'], t), HIM, 1 - soft((t - 3.5) / .7)); out['Things']['Reach'] = eyes(lit(turns(film['Things']['Here_Loop'], t), 1., np.interp(t, (ON, ON + .05), (.3, 1))), e, (YAW + a) * (1 - g) + y * g, (PITCH + b) * (1 - g) + p * g)
# and to her, as the film has him sit when she speaks. The current goes once more, and with it the hour: when it comes back the clock on the wall is where it was. The radio has its own
t = clock(1.8); s = soft(t / 1.1); her = turns(film['Things']['Here_Loop'], t); y, p = looks(her, E); a, b = breath(t, 6.)
for w in HIS: out[w]['Back'] = mix(turns(film[w]['Alone_Loop'], t + LONG), turns(film[w]['Here_Loop'], t), s)
out['NigarHere']['Back'] = turns(film['NigarHere']['Here_Loop'], t + LONG); e = seat(turns(film['Things']['Alone_Loop'], t + LONG), E) * (1 - s[:, None]) + seat(her, E) * s[:, None]; out['Things']['Back'] = eyes(lit(her, np.interp(t, (.24, .32, .56, .60, .66, .74, .84, 1.), (1, 0, 0, .7, .15, .75, .55, 1)), 1.), e, (YAW + a) * (1 - s) + y * s, (PITCH + b) * (1 - s) + p * s)

said = json.loads((ROOT / 'Art/genesis/room/acts.json').read_text(encoding='utf-8'))['acts']
cues = [['Come', at, name, loud, bone] for name, at, loud, bone in said['Enter']['sounds'] if at < 9] + [['Come', 8.74, 'Signal_relay', .25, 'kettle'], ['Hour', .27, 'Signal_relay', .3, 'kettle'], ['Reach', .1, 'cloth_move', .2, 'eye'], ['Reach', ON, 'click', .5, 'kettle'], ['Reach', ON + .05, 'radio_hiss', .9, 'kettle'], ['Reach', OFF, 'click', .32, 'kettle'], ['Back', .29, 'Signal_relay', .3, 'kettle'], ['Back', .58, 'Signal_relay', .2, 'kettle'], ['Back', .8, 'cloth_move', .14, 'eye']]
DRAWS = [['Come', .7, 4.95, 'NigarHere.neck_01'], ['Come', 4.95, 6.5, 'kettle'], ['Come', 6.5, 99, 'NigarHere.neck_01'], ['Hour', 0, .7, 'NigarHere.neck_01'], ['Hour', .7, 99, ''], ['Calls_Loop', 0, 99, '']]   # where he looks who leaves the mouse alone
live = dict(free=FREE, leads=LEADS, draws=DRAWS, clocks=dict(Sit_Loop=22 * 60 + 9, Hour=23 * 60 + 16, Back=[22 * 60 + 9, .45]), hums=[['Genesis/Signal_hiss', .5, *RADIO[:2], RADIO[2] + .12, ['Hour', 'Calls_Loop', 'Reach']]], cues=cues, radio=[*RADIO, -20],
            asks=[*([w, '', RADIO[0], RADIO[1], RADIO[2] + .30] for w in ('Hour', 'Calls_Loop')), ['Ask_Loop', 'glass', 0, 0, .17]])   # over what his hand is asked for: the word for the key stands there
(ROOT / 'Art/genesis/room/live.json').write_text(json.dumps(live, separators=(',', ':')) + '\n', encoding='utf-8')
for b in A: A[b][2].update(out[b])
size = reel.write(AT / 'otaq.reel', {b: (n, (np.array(r)[:, :3], np.array(r)[:, 3:]), acts) for b, (n, r, acts) in A.items()}); print('otaq.reel', size, 'bytes', {a: round((len(c[0]) - 1) / FPS, 2) for a, c in out['Things'].items()})
