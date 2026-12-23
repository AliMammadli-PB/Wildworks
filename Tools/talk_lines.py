"""What the others say and what Ali answers, from his script to the game. Reads the script's texts, the table of where each is heard and Ali's own lines
(dialoq.json, yerler.json, sesler.json of the project's design folder) into Tools/talk.json, or that file alone, and writes
Source/Wildworks/GenesisTalk.inl (every part of every scene) and GenesisTales.inl (the names of the tapes, Tools/tales.json);
the pages' words go to Tools/notes.json (then Tools/notes_art.py). Lists what is to be recorded: Art/genesis/tale/<id>_<AZ|EN|TR>.flac.
  python3 Tools/talk_lines.py [<dialoq.json> <yerler.json> <sesler.json> [the version whose texts are in the game: 0.9.1]]"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; SRC = ROOT / 'Source/Wildworks'; FILE = ROOT / 'Tools/talk.json'
load = lambda f: json.loads(Path(f).read_text(encoding='utf-8'))
LANGS = ('az', 'en', 'tr')
WHO = {'ƏLİ': 'Ali', 'NİGAR': 'Nigar', 'İLKİN': 'Ilkin', 'RAUF': 'Rauf', 'SEVDA': 'Sevda', 'GENESIS': 'GENESIS'}
if len(sys.argv) > 3:
    said, places, own = {x['id']: x for x in load(sys.argv[1])}, load(sys.argv[2]), {x['id']: x for x in load(sys.argv[3])}
    upto = [int(n) for n in (sys.argv[4] if len(sys.argv) > 4 else '0.9.1').split('.')]
    due = lambda e: e['version'][0].isdigit() and [int(n) for n in e['version'].split(' ')[0].split('.')] <= upto
    whole = own['story_genesis_1']; cut = {k: whole[k].split(' ', 1) for k in LANGS}   # GENESIS speaks between its two halves
    for n, half in enumerate('ab'): own['story_genesis_1' + half] = {'id': 'story_genesis_1' + half, 'rude': False, **{k: cut[k][n] for k in LANGS}}
    def part(i, after, **more):
        x = own.get(i) or said[i]
        if i in own and x.get('rude'): more = {'rude': 1, **more}   # a strong line with no calm half: silence without swearing
        return {'id': i, 'who': 'Ali' if i in own else WHO[x['who']], 'after': after, **{k: x[k] for k in LANGS}, **more}
    scenes = {}
    for e in places:
        if not due(e) or e['kind'] not in ('tale', 'note', 'call'): continue
        row = scenes.setdefault(f"{e['kind']}.{e['id']}", [])
        first = e['after'][:e['after'].index('|')] if '|' in e['after'] else e['after']   # of two answers the one that needs nothing not yet built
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
    if 'note.orange_canopy' in scenes: scenes['note.orange_canopy'].insert(0, part('story_knot_1', True))
    pages, notes = {e['id']: e['play'] for e in places if e['kind'] == 'note' and due(e)}, {n['id']: n for n in load(ROOT / 'Tools/notes.json')}
    sign = {'NİGAR': ' N.', 'RAUF': ' R.'}
    for name, ids in pages.items():
        for k in LANGS: notes[name][k] = ' / '.join(said[i][k] + ('' if said[i][k].endswith((' N.', ' R.')) else sign.get(said[i]['who'], '')) for i in ids)
    cold = {**notes['camp'], 'id': 'camp_cold', 'where': 'The old camp, where no fire was ever built'}
    for k in LANGS: cold[k] = said['X001'][k] + ' ' + notes['camp'][k].split('. ', 1)[1]
    notes['camp_cold'] = cold
    # What the script changes only later keeps its old words, in one part.
    old = lambda i, who, x: {'id': i, 'who': who, 'after': False, **{k: ' '.join(x[k]) if isinstance(x[k], list) else x[k] for k in LANGS}}
    for n, tale in enumerate(load(ROOT / 'Tools/tales.json')):
        if f'tale.{n}' not in scenes: scenes[f'tale.{n}'] = [old(f'T{n}', 'Ilkin', tale)] + ([part('story_lasttape_1', True)] if n == 8 else [])
    for n, name in enumerate(('last_call', 'lighthouse')):
        if f'call.{name}' not in scenes: scenes[f'call.{name}'] = [old(f'C{n + 1}', 'Nigar', notes[name])]
    (ROOT / 'Tools/notes.json').write_text(json.dumps(list(notes.values()), ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    tapes = load(ROOT / 'Tools/tales.json')
    for e in places:
        if e['kind'] == 'tale' and e.get('title') and due(e): tapes[int(e['id'])]['name'] = [e['title'][k] for k in ('en', 'az', 'tr')]
    (ROOT / 'Tools/tales.json').write_text(json.dumps(tapes, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    FILE.write_text(json.dumps(scenes, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
scenes = load(FILE)
q = lambda s: 'TEXT("%s")' % s.replace('Cenesis', 'GENESIS').replace('Genesis is', 'GENESIS is').replace('\\', '\\\\').replace('"', '\\"')
row = lambda key, p: '\t{%s,%s,%s,%s,%d,{%s}},' % (q(key), q(p['id']), q(p['who']), 'true' if p['after'] else 'false', p.get('rude', 0), ','.join(q(p[k]) for k in LANGS))
(SRC / 'GenesisTalk.inl').write_text('// Written by Tools/talk_lines.py from Tools/talk.json. Azerbaijani, English, Turkish. Do not edit.\n' + '\n'.join(row(k, p) for k, s in scenes.items() for p in s) + '\n', encoding='utf-8')
(SRC / 'GenesisTales.inl').write_text('// Written by Tools/talk_lines.py from Tools/tales.json. English, Azerbaijani, Turkish.\n' + '\n'.join('\t\t{{%s}},' % ','.join(q(n) for n in t['name']) for t in load(ROOT / 'Tools/tales.json')) + '\n', encoding='utf-8')
parts = {p['id']: p for s in scenes.values() for p in s}
left = [i for i in parts if not i.startswith('story_') and any(not (ROOT / f'Art/genesis/tale/{i}_{k.upper()}.flac').exists() for k in LANGS)]
print(len(scenes), 'scenes,', len(parts), 'parts;', len(left), 'still to be recorded:', ' '.join(left))
