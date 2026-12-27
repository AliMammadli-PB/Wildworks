"""What the others say and what Ali answers, from his script to the game. Reads the script's texts, the table of where each is heard and Ali's own lines
(dialoq.json, yerler.json, sesler.json of the project's design folder) into Tools/talk.json, or that file alone, and writes
Source/Wildworks/GenesisTalk.inl (every part of every scene) and GenesisTales.inl (the names of the tapes, Tools/tales.json);
the pages' words go to Tools/notes.json (then Tools/notes_art.py). Lists what is to be recorded: Art/genesis/tale/<id>_<AZ|EN|TR>.flac.
Tools/films.json (the shots of the films, from the project's design/kino) gives GenesisFilms.inl: when each line of a film begins.
Once a film is made, Tools/<name>_cut.json (the project's design/kino/<name>-vaxt.json) says which lines it kept and when: that goes before the shots.
  python3 Tools/talk_lines.py [<dialoq.json> <yerler.json> <sesler.json> [the last step whose texts are in the game: 5]]"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; SRC = ROOT / 'Source/Wildworks'; FILE = ROOT / 'Tools/talk.json'
load = lambda f: json.loads(Path(f).read_text(encoding='utf-8'))
LANGS = ('az', 'en', 'tr')
WHO = {'ƏLİ': 'Ali', 'GƏNC ƏLİ': 'Young', 'NİGAR': 'Nigar', 'İLKİN': 'Ilkin', 'RAUF': 'Rauf', 'SEVDA': 'Sevda', 'GENESIS': 'GENESIS', 'ARXİV': 'Archive', 'NÖVBƏTÇİ': 'Officer', 'PATRUL': 'Patrol', 'FİNCAN': 'Cup'}
# What is knocked on metal is heard and read: whoever plays without sound must not miss it. One recording for all languages.
KNOCKS = {'knock_six': {'az': '(dəmirə iki tez zərbə, fasilə, üçüncü)', 'en': '(two quick knocks on metal, a pause, a third)', 'tr': '(demire iki hızlı vuruş, ara, üçüncü)'},
          'knock_one': {'az': '(bir zərbə)', 'en': '(one knock)', 'tr': '(bir vuruş)'}}
# The way to the end, cut where the player has something to do (GenesisEnd.cpp).
SCENES = {
    'confession': 'D083 story_ownvoice_1 D085 D086 D087 D088 story_confess_1 D090', 'computer': 'D106 D107 D108 D109', 'resume': 'D122 D123',
    'knock': 'D124 knock_six D125 knock_one', 'order': 'D126', 'relay': 'story_relay_1', 'right': 'D128 D129 D130 knock_six story_six_1 D132 D133 D134 D135',
    'voice': 'story_answer_1', 'knocked': 'knock_one story_answer_1', 'live': 'D137 D138 D139 D140 D141 story_everynight_1 D143 D144 D145',
    'shore': 'D146 D148 D149', 'shore_boot': 'D146 D147 D149', 'wait': 'D150 D151', 'wait_cold': 'D150 X011', 'flash': 'D092 D093 D094', 'ship': 'X003',
    'hello': 'D033', 'cup': 'D034 story_cup_1', 'boot': 'story_boot_1', 'sugarless': 'story_sugarless_1',   # GenesisThings.cpp
    'census_two': 'D101', 'census_none': 'D100', 'census_zero': 'D206', 'census_fawn': 'D207', 'aerial': 'D104', 'aerial_early': 'X006',   # GenesisAfter.cpp
    'job': 'D203 D204 D205', 'night': 'D208 D209 D210',
    'early_boat': 'D176', 'early_snow': 'D177', 'early_lamp': 'D178'}
# The first half hour (GenesisFriends.cpp). Nigar's first call is heard in two halves, cut from one recording: 3.25 s into Art/genesis/tale/D030_AZ.flac.
HALVES = {'D030a': {'az': 'Əli! Mən şərqdə... əlimi tərpədə bilirəm.', 'en': "Ali! I'm east of... I can move my hand.", 'tr': 'Ali! Ben doğuda... elimi oynatabiliyorum.'},
          'D030b': {'az': 'Rauf qarlı dağa düşdü. Eşidirsənsə...', 'en': 'Rauf landed on the snowy mountain. If you can hear...', 'tr': 'Rauf karlı dağa düştü. Duyuyorsan...'}}
WORDS = {'word.smoke': 'D041', 'word.handle': 'D038', 'word.promise': 'lonely_3', 'word.search': 'lonely_1',
         'tape.hangar': 'D014 D015 D016 story_tape_hangar', 'tape.glass': 'D018 story_tape_glass', 'tape.table': 'D012 D013 story_tape_table', 'tape.last': 'D028 story_tape_last'}   # his answer last; the others recorded for the opening film, most of them cut from it
if len(sys.argv) > 3:
    said, places, own = {x['id']: x for x in load(sys.argv[1])}, load(sys.argv[2]), {x['id']: x for x in load(sys.argv[3])}
    upto = int(sys.argv[4]) if len(sys.argv) > 4 else 5
    due = lambda e: e.get('step', 99) <= upto
    whole = own['story_genesis_1']; cut = {k: whole[k].split(' ', 1) for k in LANGS}   # GENESIS speaks between its two halves
    for n, half in enumerate('ab'): own['story_genesis_1' + half] = {'id': 'story_genesis_1' + half, 'rude': False, **{k: cut[k][n] for k in LANGS}}
    def part(i, after, **more):
        if i in KNOCKS: return {'id': i, 'who': 'Knock', 'after': after, **KNOCKS[i]}
        x = own.get(i) or said[i]
        if i in own and x.get('rude'): more = {'rude': 1, **more}   # a strong line with no calm half: silence without swearing
        return {'id': i, 'who': 'Ali' if i in own else WHO[x['who']], 'after': after, **{k: x[k] for k in LANGS}, **more}
    scenes = {}
    for e in places:
        if not due(e) or e['kind'] not in ('tale', 'note', 'page', 'call') or not e['play']: continue
        row = scenes.setdefault(f"{'note' if e['kind'] == 'page' else e['kind']}.{e['id']}", [])
        first = e['after'][:e['after'].index('|')] if '|' in e['after'] else e['after']   # of two answers the one that needs nothing not yet built
        if (e['kind'], e['id']) == ('tale', '1'): first = ['X002', 'D047']   # which of them: Fits, GenesisTalk.cpp
        for after, ids in ((False, e['play']), (True, first)):
            for i in ids:
                x = own.get(i) or said[i]
                if x.get('as') == 'paper': continue
                if not x.get('clean'): row.append(part(i, after)); continue
                soft = said[x['clean']]   # without swearing another sentence stands in the middle
                row.append(part(i, after, rude=1)); mild = part(i, after, rude=-1); mild['id'] = i + 'c'
                for k in LANGS:
                    a = [s for s in __import__('re').split(r'(?<=[.?!])\s+(?=\S)', x[k])]; a[1] = soft[k]; mild[k] = ' '.join(a)
                row.append(mild)
    # The first call: he lies there, it comes, he cannot answer, he gets up.
    if 'call.start' in scenes: s = scenes['call.start']; s.insert(0, s.pop(next(n for n, p in enumerate(s) if p['id'] == 'D029')))
    for p in scenes.get('call.start', []): p['after'] = False
    if 'call.start' in scenes:
        for p in scenes['call.start']:
            if p['id'] == 'D030': p.update(id='D030a', **HALVES['D030a'])
        scenes['call.rest'] = [{'id': 'D030b', 'who': 'Nigar', 'after': False, **HALVES['D030b']}]
    for key, ids in WORDS.items(): scenes[key] = [part(i, False) for i in ids.split()]
    if 'note.orange_canopy' in scenes: scenes['note.orange_canopy'].insert(0, part('story_knot_1', True))
    pages, notes = {e['id']: e['play'] for e in places if e['kind'] in ('note', 'page') and e['play'] and due(e)}, {n['id']: n for n in load(ROOT / 'Tools/notes.json')}
    sign = {'NİGAR': ' N.', 'RAUF': ' R.'}
    for name, ids in pages.items():
        if name == 'captain' and name in notes: continue   # its nights are counted there
        notes.setdefault(name, {'id': name, 'where': 'The observatory', 'kind': 'log'})
        for k in LANGS: notes[name][k] = ' / '.join(said[i][k] + ('' if said[i][k].endswith((' N.', ' R.')) else sign.get(said[i]['who'], '')) for i in ids)
    for name in ('last_call', 'lighthouse'): notes.pop(name, None)   # the old calls
    cold = {**notes['camp'], 'id': 'camp_cold', 'where': 'The old camp, where no fire was ever built'}
    for k in LANGS: cold[k] = said['X001'][k] + ' ' + notes['camp'][k].split('. ', 1)[1]
    notes['camp_cold'] = cold
    for name, ids in SCENES.items(): scenes[f'scene.{name}'] = [part(i, False) for i in ids.split()]
    calm = part('D142', False, rude=-1); live = scenes['scene.live']; live.insert(next(n for n, p in enumerate(live) if p['id'] == 'story_everynight_1'), calm)
    (ROOT / 'Tools/notes.json').write_text(json.dumps(list(notes.values()), ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    tapes = load(ROOT / 'Tools/tales.json')
    for e in places:
        if e['kind'] == 'tale' and e.get('title') and due(e): tapes[int(e['id'])]['name'] = [e['title'][k] for k in ('en', 'az', 'tr')]
    (ROOT / 'Tools/tales.json').write_text(json.dumps(tapes, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    # The films: every line with the shot it is heard over. The two halves of the opening are one film.
    films, begins = {}, 0
    for f in load(ROOT / 'Tools/films.json')['films']:
        name = {'C01-C03': 'Opening', 'C04-C05': 'Opening', 'C14': 'Light', 'C24': 'End1', 'C25': 'End2', 'C26': 'End3', 'C27': 'End4'}.get(f['film'])
        if not name: continue
        begins = films[name]['seconds'] if name in films else 0
        film = films.setdefault(name, {'seconds': 0, 'shots': [], 'lines': []}); film['seconds'] += f['seconds']
        for s in f['shots']:
            film['shots'].append(round(begins + s['start'], 2))
            film['lines'] += [{**part(i, False), 'at': round(begins + s['start'] + .3, 2)} for i in s['lines'] if not said[i].get('coop')]
    scenes['films'] = films
    FILE.write_text(json.dumps(scenes, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
scenes = load(FILE); films = scenes.pop('films')
for f in map(load, sorted((ROOT / 'Tools').glob('*_cut.json'))):   # a film that is made: its own length, only the lines it kept, each when it is said there
    film = films[f['film']]; known = {p['id']: p for p in film['lines']}
    film['seconds'] = f['seconds']; film['lines'] = [{**known[l['id']], 'at': l['start']} for l in f['lines']]
q = lambda s: 'TEXT("%s")' % s.replace('Cenesis', 'GENESIS').replace('Genesis is', 'GENESIS is').replace('\\', '\\\\').replace('"', '\\"')
row = lambda key, p: '\t{%s,%s,%s,%s,%d,{%s}},' % (q(key), q(p['id']), q(p['who']), 'true' if p['after'] else 'false', p.get('rude', 0), ','.join(q(p[k]) for k in LANGS))
(SRC / 'GenesisTalk.inl').write_text('// Written by Tools/talk_lines.py from Tools/talk.json. Azerbaijani, English, Turkish. Do not edit.\n' + '\n'.join(row(k, p) for k, s in scenes.items() for p in s) + '\n', encoding='utf-8')
(SRC / 'GenesisTales.inl').write_text('// Written by Tools/talk_lines.py from Tools/tales.json. English, Azerbaijani, Turkish.\n' + '\n'.join('\t\t{{%s}},' % ','.join(q(n) for n in t['name']) for t in load(ROOT / 'Tools/tales.json')) + '\n', encoding='utf-8')
(SRC / 'GenesisFilms.inl').write_text('// Written by Tools/talk_lines.py from Tools/films.json. A film, a line of it, and the second it may begin at. Azerbaijani, English, Turkish.\n' + '\n'.join(
    '\t{%s,%s,%s,%sf,{%s}},' % (q(n), q(p['id']), q(p['who']), float(p['at']), ','.join(q(p[k]) for k in LANGS)) for n, f in films.items() for p in f['lines']) + '\n', encoding='utf-8')
parts = {p['id']: p for s in [*scenes.values(), *(f['lines'] for f in films.values())] for p in s}
left = [i for i in parts if not i.startswith(('story_', 'lonely_', 'knock_', 'D034')) and any(not (ROOT / f'Art/genesis/tale/{i}_{k.upper()}.flac').exists() for k in LANGS)]
print(len(scenes), 'scenes,', len(parts), 'parts;', len(left), 'still to be recorded:', ' '.join(left))
