"""Where everything stands in the room of the story's first scene: Art/genesis/room/layout.json, and acts.json of the moved scene (Tools/room_acts.py: its lamps and its sounds) to Source/Wildworks/GenesisRoomSet.inl.
Door, kettle, spoon, saucers and his glass are not in it: they are bones of RoomProps.
The stages of the other scenes come after it, each out of Art/genesis/stages/<name>/stage.json: {"puts": [[piece, x, y, z, yaw]], "lights": [{pos, to, watt, kelvin, size, reach, stays, shines}],
"ev", "white", "lens", "clock" (minutes), "night" (the storm outside Coast 4)}, and its acts.json.
  python3 Tools/room_set.py"""
import json, math, struct
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
AT, OUT = ROOT / 'Art/genesis/room', ROOT / 'Source/Wildworks/GenesisRoomSet.inl'
MOVES = ('GX_RoomDoor', 'GX_RoomKettle', 'GX_RoomGlass', 'GX_RoomGlassEmpty')
RADIO = '/Game/Genesis/Found/GX_Radio/StaticMeshes/GX_Radio', '/Game/Genesis/Found/GX_RadioCrank/StaticMeshes/GX_RadioCrank'
# where the moved scene has things other than the picture H01a had them (scene.py of the design: sehne-1); yaw as in the layout
FILM = {'chair_eli': ((-.42, -.36, 0), 178), 'radio': ((-.20, .80, .76), 4), 'book': ((-.86, .50, .76), 14), 'pen': ((-.60, .42, .76), 62), 'basin': ((.270, -.175, 0), 0)}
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
for k, p in shot['items'].items(): put(p if k not in FILM else {**p, 'pos': FILM[k][0], 'yaw': FILM[k][1]})
film = json.loads((AT / 'acts.json').read_text(encoding='utf-8'))
COLD = {'Clock': -2, 'RadioLamp': -1}   # red and green, by no temperature
lamps = [(*l['pos'], l['watt'] if l['name'] != 'RadioLamp' else .035, COLD.get(l['name'], l['kelvin'] or 0), l['size'], *(l['to'] or (0, 0, 0)), l['name'] in ('RadioLamp', 'Fire', 'Bounce.003'), l['shines']) for l in film['lights']]   # what burns without the generator: the radio's battery, the fire, the lamp outside
cues = [(act, t, s, l, b) for act, a in film['acts'].items() for s, t, l, b in a['sounds']]
def table(name, rows, lamps, cues, ev, white, lens, clock, night):   # C++ has no empty tables: a piece without a name is nothing
    return [f'const FPut Puts_{name}[]={{', *(f'\t{{{q(a)},{n(x)},{n(y)},{n(z)},{n(w)}}},' for a, x, y, z, w in rows or [('', 0, 0, 0, 0)]), '};',
            f'const FGlow Glows_{name}[]={{', *(f'\t{{{",".join(map(n, g[:10]))},{str(g[10]).lower()},{str(g[11]).lower()}}},' for g in lamps), '};',
            f'const FCue Cues_{name}[]={{', *(f'\t{{{q(a)},{n(t)},{q(s)},{n(l)},{q(b)}}},' for a, t, s, l, b in cues or [('', 0, '', 0, '')]), '};'], \
        f'\t{{{q(name)},Puts_{name},Glows_{name},Cues_{name},{n(ev)},{n(white)},{n(lens)},{int(clock)},{str(bool(night)).lower()}}},'
stages = [table('otaq', rows, [(*g[:9], 9, *g[9:]) for g in lamps], cues, -5.9, 3500, 81.2, 22 * 60 + 9, True)]
for f in sorted((ROOT / 'Art/genesis/stages').glob('*/stage.json')):
    s, a = json.loads(f.read_text(encoding='utf-8')), json.loads((f.parent / 'acts.json').read_text(encoding='utf-8'))
    stages.append(table(f.parent.name, s['puts'], [(*l['pos'], l['watt'], l.get('kelvin') or 0, l['size'], *(l.get('to') or (0, 0, 0)), l.get('reach', 9), l.get('stays', False), l.get('shines', True)) for l in s['lights']],
        [(act, t, s1, l1, b) for act, x in a['acts'].items() for s1, t, l1, b in x['sounds']], s['ev'], s['white'], s['lens'], s.get('clock', 0), s.get('night', False)))
out = ['// Written by Tools/room_set.py out of Art/genesis/room and Art/genesis/stages. Metres and degrees as in Blender. Do not edit.', *(l for t, _ in stages for l in t), 'const FStage Stages[]={', *(r for _, r in stages), '};']
OUT.write_text('\n'.join(out) + '\n', encoding='utf-8'); print(len(rows), 'pieces,', len(lamps), 'lamps,', len(cues), 'sounds,', len(stages), 'stages')
