"""What Ali, the one who is played, says to himself, from Tools/ali.json to Source/Wildworks/GenesisSelf.inl. The triggers are the ones the game tells of.
  python3 Tools/self_lines.py [<sesler.json to take over first>]"""
import json, re, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; SRC = ROOT / 'Source/Wildworks'; FILE = ROOT / 'Tools/ali.json'
if len(sys.argv) > 1: shutil.copyfile(sys.argv[1], FILE)
rows = json.loads(FILE.read_text(encoding='utf-8')) if FILE.exists() else []
code = ''.join(f.read_text(encoding='utf-8') for f in SRC.glob('*.cpp'))
known = set(re.findall(r'"((?:hurt|low|hunt|again|tree|boar|wolf|wrong|miss|no|cannot|too|eat|bed|boat|truck|house|swim|dark|see|first|friend)\.[a-z.]+)"', code)) | set(re.findall(r'(?:Self|Turn)\((?:TEXT\()?"([a-z.]+)"', code))
known |= {'wrong', 'friend.in', 'friend.out', 'friend.down', 'see.sea', 'see.lake', 'see.giant', 'see.tree', 'swim', 'first.night', 'first.morning', 'first.rain', 'first.thunder', 'thunder', 'goal.House'} | {f'era.{n}' for n in range(1, 9)}
items = set(re.findall(r"^add\('(\w+)'", (ROOT / 'Tools/genesis_catalog.py').read_text(encoding='utf-8'), re.M)) | set('Stone Branch Fiber Leaf Clay IronOre CopperOre Coal'.split())
goals = set(re.findall(r'^\t+\{"(\w+)",\d+,(?:true|false),SAY', (SRC / 'GenesisEra.cpp').read_text(encoding='utf-8'), re.M))
known |= {f'goal.{g}{a}' for g in goals for a in ('', 'Auto')} | {f'{h}.{i}' for h in ('take', 'make', 'build', 'again') for i in items}
known |= {f'lack.{i}' for i in items | {'Burn', 'Power'}}  # what is wanting, by its name (SelfLacks)
known |= {'chess.' + s for s in 'sit slip blunder lost took good gift pressed losing winning long win lose resign draw'.split()}
known |= {'story.' + s for s in 'radio knock cup knot letter boot saved sugarless logbook ownvoice confess lever lasttape genesis relay six answer everynight tape'.split()}
LOST = {'169', '433', '435', '436'}  # what he says of friends who may be dead (design/ilkin/qaydalar.md): not once they have answered
wrong, ids, out = [], set(), []
text = lambda s: s.replace('\\', '\\\\').replace('"', '\\"')
for r in rows:
    if r['on'] not in known: wrong.append(f"{r['id']}: the game knows no {r['on']}")
    if r['id'] in ids or not re.fullmatch(r'[a-z0-9_]+', r['id'].lower()): wrong.append(f"{r['id']}: not a name of its own")
    if any(not r.get(k, '').strip() for k in ('az', 'en', 'tr')): wrong.append(f"{r['id']}: a language is missing")
    ids.add(r['id'])
    out.append('\t{TEXT("%s"),TEXT("%s"),%s,%s,%s,%s,TEXT("%s"),TEXT("%s"),TEXT("%s")},' % (r['id'], r['on'], *('true' if v else 'false' for v in (r.get('once'), r.get('rude'), r.get('pair'), r.get('no') in LOST)), *(text(r.get(k, '')) for k in ('az', 'en', 'tr'))))
clean = {}
for r in rows: clean.setdefault(r['on'], []).append(not r.get('rude'))
dirty = [k for k, v in clean.items() if not any(v)]
(SRC / 'GenesisSelf.inl').write_text('// Written by Tools/self_lines.py from Tools/ali.json. Do not edit.\n' + '\n'.join(out) + ('\n' if out else ''), encoding='utf-8')
print(len(rows), 'lines for', len(clean), 'triggers;', len(known - set(clean)), 'triggers have none')
if dirty: print('only with swearing:', ', '.join(dirty))
if wrong: print('\n'.join(wrong)); sys.exit(1)
