"""Where everything stands in the room of the story's first scene: Art/genesis/room/layout.json (and anim.json, when the clips are there) to Source/Wildworks/GenesisRoomSet.inl.
Door, kettle and his glass are not in it: they move, so they are bones of RoomProps.
  python3 Tools/room_set.py"""
import json, math, struct
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
AT, OUT = ROOT / 'Art/genesis/room', ROOT / 'Source/Wildworks/GenesisRoomSet.inl'
MOVES = ('GX_RoomDoor', 'GX_RoomKettle', 'GX_RoomGlass', 'GX_RoomGlassEmpty')
RADIO = '/Game/Genesis/Found/GX_Radio/StaticMeshes/GX_Radio', '/Game/Genesis/Found/GX_RadioCrank/StaticMeshes/GX_RadioCrank'
# act and moment of anim.json -> sound (under /Game/Audio or /Game/Genesis), loudness, where it comes from. Its 'tap' is not here: that one sound runs through the whole story (Signal_glass, Tools/story_lines.py)
SOUND = {'step': ('step_wetwood', .5, 'NigarHere.ball_r'), 'latch': ('door_latch', .6, 'door'), 'door': ('door_plank', .8, 'door'), 'shut': ('door_shut2', .8, 'door'), 'kettle': ('kettle_put', .6, 'kettle'), 'lift': ('kettle_lift', .5, 'kettle'), 'take': ('cloth_move', .4, 'glass'),
         'pour': ('tea_pour', .7, 'stream'), 'stir': ('tea_stir', .5, 'spoon'), 'back': ('glass_put', .5, 'glass'), 'cloth': ('cloth_move', .3, 'NigarHere.spine_03')}
j = json.loads((AT / 'layout.json').read_text(encoding='utf-8')); shot = j['shots']['H01a']
q, n = (lambda s: f'TEXT("{s}")'), (lambda v: f'{float(v):.4f}f')
rows, turn = [], lambda x, y, a: (x * math.cos(math.radians(a)) - y * math.sin(math.radians(a)), x * math.sin(math.radians(a)) + y * math.cos(math.radians(a)))
def parts(f):   # a file of several meshes comes in as so many pieces
    if not (AT / f'{f}.glb').exists(): return [f]
    b = (AT / f'{f}.glb').read_bytes(); m = [n['name'] for n in json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])['nodes'] if 'mesh' in n]; return m if len(m) > 1 else [f]
def put(p):
    if p['file'] in MOVES: return
    x, y, z = p['pos']; yaw = p['yaw']
    if p['file'] == 'GX_FieldRadio':   # the game's own copy of it looks a quarter to the left, and its crank is a model by itself (Tools/story_models.py)
        yaw -= 90; dx, dy = turn(-.014, .126, yaw); rows.append((RADIO[0], x, y, z, yaw)); rows.append((RADIO[1], x + dx, y + dy, z + .085, yaw)); return
    rows.extend((n, x, y, z, yaw) for n in parts(p['file']))
for p in j['fixed'].values(): [put(o) for o in (p if isinstance(p, list) else [p])]
for p in shot['items'].values(): put(p)
lamps = []
for k, l in j['lights'].items():
    w = shot['lights'][k]
    if 'pos' in l: x, y, z = l['pos']
    else: r = shot['items']['radio']; dx, dy = turn(*l['local_to_radio'][:2], r['yaw']); x, y, z = r['pos'][0] + dx, r['pos'][1] + dy, r['pos'][2] + l['local_to_radio'][2]
    lamps.append((x, y, z, w, l.get('kelvin', -2 if k == 'clock' else -1), l.get('radius', .05), k in ('radio', 'fire')))
r = shot['items']['radio']; dx, dy = turn(.055, -.075, r['yaw']); lamps.append((r['pos'][0] + dx, r['pos'][1] + dy, r['pos'][2] + .15, .02, 2500, .02, False))   # the light of its dial
cues = []
if (AT / 'anim.json').exists():
    for act, c in json.loads((AT / 'anim.json').read_text(encoding='utf-8')).items():
        for what, t in (c.get('events', c) if isinstance(c, dict) else {}).items():
            if what not in SOUND: continue
            for t0 in (t if what == 'step' else [t[0] if isinstance(t, list) else t]): cues.append((act, t0, *SOUND[what]))
cues = cues or [('Tea', 0, 'glass', 0, 'glass')]
out = ['// Written by Tools/room_set.py out of Art/genesis/room. Metres and degrees as in Blender. Do not edit.', 'const FPut Puts[]={', *(f'\t{{{q(a)},{n(x)},{n(y)},{n(z)},{n(w)}}},' for a, x, y, z, w in rows), '};',
       'const FGlow Glows[]={', *(f'\t{{{",".join(map(n, g[:6]))},{str(g[6]).lower()}}},' for g in lamps), '};', 'const FCue Cues[]={', *(f'\t{{{q(a)},{n(t)},{q(s)},{n(l)},{q(b)}}},' for a, t, s, l, b in cues), '};']
OUT.write_text('\n'.join(out) + '\n', encoding='utf-8'); print(len(rows), 'pieces,', len(lamps), 'lamps,', len(cues), 'sounds')
