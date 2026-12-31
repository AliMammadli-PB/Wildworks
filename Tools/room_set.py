"""Where everything stands on a stage, its lamps and its sounds, in the file the game reads (FGXRoom, Source/Wildworks/GenesisRoom.cpp): Content/Genesis/Stages/<stage>.json, beside the reel of how all move.
  otaq, the room of the first scene: out of Art/genesis/room/layout.json and acts.json of the moved scene (Tools/room_acts.py). Door, kettle, spoon, saucers and his glass are not in it: they are bones of RoomProps
  the others: out of Art/genesis/stages/<name>/stage.json (Tools/stage_acts.py): {"puts": [[piece, x, y, z, yaw]], "lights": [{pos, to, watt, kelvin, size, reach, stays, shines, cone and soft (of one that throws a cone, in degrees), whom (it lights nobody else)}], "ev", "white", "lens",
  "clock" (minutes; "clocks" {act: minutes} in scene.json: from that act on, and it stands still), "night" (the storm outside Coast 4), "worn": [[body, whose, [acts]]]}, and its acts.json
Metres and degrees as in Blender.
  python3 Tools/room_set.py"""
import json, math, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
AT, OUT = ROOT / 'Art/genesis/room', ROOT / 'Content/Genesis/Stages'
MOVES = ('GX_RoomDoor', 'GX_RoomKettle', 'GX_RoomGlass', 'GX_RoomGlassEmpty')
RADIO = '/Game/Genesis/Found/GX_Radio/StaticMeshes/GX_Radio', '/Game/Genesis/Found/GX_RadioCrank/StaticMeshes/GX_RadioCrank'
# where the moved scene has things other than the picture H01a had them (scene.py of the design: sehne-1); yaw as in the layout
FILM = {'chair_eli': ((-.42, -.36, 0), 178), 'radio': ((-.20, .80, .76), 4), 'book': ((-.86, .50, .76), 14), 'pen': ((-.60, .42, .76), 62), 'basin': ((.270, -.175, 0), 0)}
j = json.loads((AT / 'layout.json').read_text(encoding='utf-8')); shot = j['shots']['H01a']
LIVE = json.loads((AT / 'live.json').read_text(encoding='utf-8')); WAS = FILM['radio']; FILM['radio'] = (tuple(LIVE['radio'][:3]), LIVE['radio'][3])   # nearer to him than in the film, where scene 2 has it: his hand goes to it (Tools/live_acts.py)
rows, turn = [], lambda x, y, a: (x * math.cos(math.radians(a)) - y * math.sin(math.radians(a)), x * math.sin(math.radians(a)) + y * math.cos(math.radians(a)))
def parts(f):   # a file of several meshes comes in as so many pieces
    if not (AT / f'{f}.glb').exists(): return [f]
    b = (AT / f'{f}.glb').read_bytes(); m = [n['name'] for n in json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])['nodes'] if 'mesh' in n]; return m if len(m) > 1 else [f]
def put(p, rows=rows, moves=MOVES):
    if p['file'] in moves: return
    x, y, z = p['pos']; yaw = p['yaw']
    if p['file'] == 'GX_FieldRadio':   # the game's own copy of it looks a quarter to the left, and its crank is a model by itself (Tools/story_models.py)
        yaw -= 90; dx, dy = turn(-.014, .126, yaw); rows.append((RADIO[0], x, y, z, yaw)); rows.append((RADIO[1], x + dx, y + dy, z + .085, yaw)); return
    rows.extend((n, x, y, z, yaw) for n in parts(p['file']))
for p in j['fixed'].values(): [put(o) for o in (p if isinstance(p, list) else [p])]
for k, p in shot['items'].items(): put(p if k not in FILM else {**p, 'pos': FILM[k][0], 'yaw': FILM[k][1]})
film = json.loads((AT / 'acts.json').read_text(encoding='utf-8'))
COLD = {'Clock': -2, 'RadioLamp': -1}   # red and green, by no temperature
def beside(l):   # what shines out of the radio goes with it
    if math.dist(l['pos'], WAS[0]) > .2: return l
    a = FILM['radio'][1] - WAS[1]; x, y = turn(l['pos'][0] - WAS[0][0], l['pos'][1] - WAS[0][1], a); way = l['to'] and [*turn(*l['to'][:2], a), l['to'][2]]; return {**l, 'pos': [FILM['radio'][0][0] + x, FILM['radio'][0][1] + y, l['pos'][2]], 'to': way}
film['lights'] = [beside(l) for l in film['lights']]
lamps = [(*l['pos'], l['watt'] if l['name'] != 'RadioLamp' else .035, COLD.get(l['name'], l['kelvin'] or 0), l['size'], *(l['to'] or (0, 0, 0)), l['name'] in ('RadioLamp', 'Fire', 'Bounce.003'), l['shines']) for l in film['lights']]   # what burns without the generator: the radio's battery, the fire, the lamp outside
cues = [(act, t, s, l, b) for act, a in film['acts'].items() for s, t, l, b in a['sounds']] + LIVE['cues']
sys.path.insert(0, str(Path(__file__).with_name('grips'))); from saxla import later   # where the look was made to stay longer, all after it comes later
MOON = (9.5, -2.5, 4.5, 60., 0, 5., 0, 0, -1, 7.2, True, False, 0, 0, '', .55, .75, 1.)   # the sky over the ground before the door: it ends before the house, for it throws no shadow
def tell(name, puts, lamps, cues, **more):
    lamps = [(*l[:5], max(l[5], .12), *l[6:]) if abs(l[0] - .12) + abs(l[1] - .6) + abs(l[2] - 1.89) < .01 else l for l in lamps]   # the lantern over the table: a flame of 3.5 cm cut the shadow of a nose out with a knife, a lit island on a dark cheek that looked like dirt (tried on her, 31 December)
    if any(q[0] == 'GX_RoomShell_Ground1' for q in puts): puts = [('GX_RoomGround', *q[1:]) if q[0] == 'GX_RoomShell_Ground1' else q for q in puts]; lamps = [*lamps, MOON]   # Tools/room_ground.py
    cues = [(c[0], later(name, c[0], c[1]), *c[2:]) for c in cues]
    r = lambda v: [round(x, 4) if isinstance(x, float) else x for x in v]; rows = lambda l: '[\n' + ',\n'.join('  ' + json.dumps(r(v), ensure_ascii=False) for v in l) + ']'
    body = ',\n'.join([*(f'"{k}": {json.dumps(v)}' for k, v in more.items()), *(f'"{k}": {rows(v)}' for k, v in (('puts', puts), ('lamps', lamps), ('cues', cues)))])
    OUT.mkdir(parents=True, exist_ok=True); (OUT / f'{name}.json').write_text('{' + body + '}\n', encoding='utf-8'); json.loads((OUT / f'{name}.json').read_text(encoding='utf-8')); print(name, len(puts), 'pieces,', len(lamps), 'lamps,', len(cues), 'sounds')
tell('otaq', rows, [(*g[:3], 7. if g[:3] == (.15, -1.35, 1.95) else g[3], *g[4:9], 9, *g[9:]) for g in lamps], cues, ev=-5.9, white=3500, lens=81.2, clock=22 * 60 + 9, night=True, **{k: LIVE[k] for k in ('clocks', 'free', 'leads', 'draws', 'hums', 'asks')})
def marked(f):   # acts seen from beside him ("out"), and those that begin somewhere else ("cut"); more: those Tools/more_acts.py adds
    J = json.loads(f.read_text(encoding='utf-8')); all_ = J['acts'] | J.get('more', {}); return {k: [n for n, a in all_.items() if a.get(w)] for k, w in (('outside', 'out'), ('cuts', 'cut')) if any(a.get(w) for a in all_.values())} | {k: J[k] for k in ('clocks', 'seat') if J.get(k)}   # seat: where he sat and which way he looked, for one who comes to the island
for f in sorted((ROOT / 'Art/genesis/stages').glob('*/stage.json')):
    s, a = json.loads(f.read_text(encoding='utf-8')), json.loads((f.parent / 'acts.json').read_text(encoding='utf-8'))
    mine = []; [put(dict(file=n, pos=(x, y, z), yaw=yaw), mine, ()) for n, x, y, z, yaw in s['puts']]
    tell(f.parent.name, mine, [(*l['pos'], l['watt'], l.get('kelvin') or 0, l['size'], *(l.get('to') or (0, 0, 0)), l.get('reach', 9), l.get('stays', False), l.get('shines', True), l.get('cone', 0), l.get('soft', 0), l.get('whom', ''), *(l.get('colour') or (1, 1, 1))) for l in s['lights']],
         [(act, t, s1, l1, b) for act, x in a['acts'].items() for s1, t, l1, b in x['sounds']], ev=s['ev'], white=s['white'], lens=s['lens'], clock=s.get('clock', 0), night=s.get('night', False), worn=s.get('worn', []), **marked(f.parent / 'scene.json'))
