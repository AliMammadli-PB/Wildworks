"""Walks through what is learned at the board in the player's house (the table in Source/Wildworks/GenesisLearn.cpp) with the recipes of genesis_catalog.py and
the goals of the ages (GenesisEra.cpp): everything that can be built belongs to one topic and stands on one shelf, and in every age there is a way to all of its
topics, to its goals and to its great step with what is open by then. Then it prints how long the learning takes, with the seconds of balance.py.
  python Tools/learn_check.py      Python alone; ends with 1 when something is wrong"""
import re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
read = lambda p: (ROOT / p).read_text(encoding='utf-8')
bad = []
def expect(good, what):
    if not good: bad.append(what); print('  WRONG:', what)
stacks = lambda t: [(i, int(n.rstrip('!'))) for n, i in (x.split('*') for x in t.split())]

R = {}
def add(key, names, group='Raw', costs='', station='', power=0, seconds=0, era=0, by='', feed='', time=0, gives='', page=0):
    R[key] = dict(group=group, cost=stacks(costs), station=station, era=era, by=by, feed=stacks(feed), time=time, gives=gives, page=page)
for line in re.findall(r'^add\(.*$', read('Tools/genesis_catalog.py'), re.M): exec(line)
for k, v in zip('Stone Branch Fiber Leaf Clay IronOre CopperOre Coal'.split(), [''] * 8): R.setdefault(k, dict(group='Raw', cost=[], station='', era=0, by='', feed=[], time=0, gives='', page=0))
BUILT = {k for k, r in R.items() if r['group'] in ('Build', 'Link')}
WET = {'Water', 'Oil', 'Fuel'}

learn = read('Source/Wildworks/GenesisLearn.cpp')
rows = re.findall(r'^\t\t\{"(\w+)",(\d+),"([^"]*)","([^"]*)","([^"]*)","([^"]*)","([^"]*)",SAY\((.*)\)\},?\s*$', learn, re.M)
expect(len(rows) == learn.split('FRow Rows[]={')[1].split('\n\t};')[0].count('\n\t\t{'), 'every line of the table is read')
T = {}
for name, era, first, hand, opens, finds, deed, words in rows:
    expect(name not in T, f'{name} stands in the table once')
    says = re.findall(r'"((?:[^"\\]|\\.)*)"', words)
    expect(len(says) == 6 and all(says[3:]) and (name.startswith('Age') or all(says[:3])), f'{name} has its words in three languages')
    if deed: n = deed.split('*'); deed = (n[0], int(n[1].rstrip('!')), n[1].endswith('!'))
    T[name] = dict(era=int(era), first=first.split(), hand=stacks(hand), opens=opens.split(), finds=finds.split(), deed=deed, step=name.startswith('Age'))

# ---- each thing in one topic, and nothing that is not there
beds = [k for r in T.values() for k in r['finds']]
expect(len(beds) == len(set(beds)) and set(beds) == {'CopperOre', 'IronOre', 'Salt', 'Coal', 'Sand', 'Oil', 'Sulfur', 'Quartz', 'Titanium'}, 'each bed is made known by one topic')
for e in range(2, 8):              # an age begins with its bed, and nobody gets on to the next without its topics (Before in GenesisLearn.cpp)
    its = [(t, r) for t, r in T.items() if r['era'] == e and not r['step']]
    expect(any(r['finds'] and not r['opens'] for t, r in its), f'age {e} has a bed to learn')
seen = {}
for t, r in T.items():
    for k in r['opens']:
        expect(k not in seen, f'{k} is opened by {t} and by {seen.get(k)}'); seen[k] = t
        expect(k in BUILT, f'{k}, opened by {t}, can be built')
        if k in R: expect(R[k]['era'] <= r['era'] or t == 'Gift', f'{k} is known in the age of {t}')
    for i, n in r['hand']: expect(i in R and i not in WET and R[i]['group'] in ('Raw', 'Craft', 'Part'), f'{i} can be carried to the board for {t}')
    for f in r['first']: expect(f in T and T[f]['era'] <= r['era'], f'{f} comes before {t}')
STORY = {'Radio', 'Antenna', 'Reader'}   # the story's own: there is one of each, given by it (GenesisSignal.cpp)
expect(BUILT - set(seen) == {'PlayerHouse'} | STORY, f'belongs to no topic: {sorted(BUILT - set(seen) - {"PlayerHouse"} - STORY)}')
era_cpp = read('Source/Wildworks/GenesisEra.cpp')
shelf = [re.findall(r'"(\w+)"', s) for s in re.findall(r'\{((?:"\w+",?)+)\}', era_cpp.split('Sets[ShelfCount]=')[1].split(';')[0])]
lying = [k for s in shelf for k in s]
expect(len(shelf) == 8 and all(len(set(s) - STORY) <= 8 for s in shelf), 'eight shelves of eight at most')
expect(len(lying) == len(set(lying)) and set(lying) == BUILT - {'RoofPeak'}, f'every thing lies on one shelf; not so: {sorted(set(lying) ^ (BUILT - {"RoofPeak"}))}')

# ---- the goals of each age, as they stand there
GOALS = []
for line in era_cpp.split('static const TArray<FGXEra> List={')[1].split('return List;')[0].splitlines():
    if re.match(r'\s*\{SAY\(', line): GOALS.append([])
    elif m := re.match(r'\s*\{"(\w+)",(\d+),(true|false),', line): GOALS[-1].append((m[1], int(m[2]), m[3] == 'true'))
LAST = len(GOALS) - 1
expect(LAST == 8 and all(GOALS), 'nine ages with their goals')

# ---- the road
open_, known = {'PlayerHouse'}, set()
dug_by_topic = {k: t for t, r in T.items() for k in r['finds']}
DUG = {'CopperOre', 'IronOre', 'Coal', 'Stone', 'Sand', 'Sulfur', 'Quartz', 'Titanium'}   # what a miner brings up
WAYS = [(r['gives'] or k, r) for k, r in R.items() if r['by'] and not r['page']]
met = lambda k: k not in dug_by_topic or dug_by_topic[k] in known   # a bed can be found from the day it is learned; he may stumble on it before, but nothing counts on that
def within(era):                   # what can be had, what can stand, and what comes by itself, with what may be built now: it grows until nothing more is added
    have, up, alone = {k for k, r in R.items() if r['group'] == 'Raw' and k not in WET and met(k)}, set(), set()
    while True:
        was = len(have) + len(up) + len(alone)
        up |= {k for k in open_ if R[k]['era'] <= era and all(i in have for i, n in R[k]['cost'])}
        have |= {k for k, r in R.items() if r['group'] in ('Craft', 'Part') and k not in WET and r['cost'] and r['era'] <= era and (not r['station'] or r['station'] in up) and all(i in have for i, n in r['cost'])}
        alone |= {k for k, r in WAYS if r['by'] in up and r['era'] <= era and all(i in have | alone for i, n in r['feed'])} | ({k for k in DUG if met(k)} if 'Miner' in up else set())
        have |= alone - WET
        if len(have) + len(up) + len(alone) == was: return have, up, alone
order = {}
for era in range(1, LAST + 1):
    order[era] = []
    while True:
        have, up, alone = within(era)
        new = [t for t, r in T.items() if t not in known and not r['step'] and t != 'Gift' and r['era'] <= era and set(r['first']) <= known
               and all(i in have for i, n in r['hand'])
               and (not r['deed'] or r['deed'][0] in (alone if r['deed'][2] else have | up))]
        if not new: break
        known |= set(new); order[era] += new
        for t in new: open_ |= set(T[t]['opens'])
    for t, r in T.items():
        if r['era'] == era and not r['step'] and t != 'Gift': expect(t in known, f'{t} can be learned in age {era}')
    for item, n, auto in GOALS[era]:
        if item in ('Station', 'Genesis'): continue
        expect(item in (alone if auto else have | up), f'the goal {item} of age {era} can be met with what is learned by then')
    steps = [r for r in T.values() if r['step'] and r['era'] == era]
    expect(len(steps) == (era < LAST), f'one great step at the end of age {era}')
    for i, n in steps[0]['hand'] if steps else []: expect(i in have, f'{i} for the great step of age {era} can be had')
if '-v' in sys.argv: [print(f'  age {e}: {", ".join(o)}') for e, o in order.items()]

# ---- how long it takes: the hands as in balance.py, and what machines make waited for once each
PICK, WOOD, ORE, CRAFT = 2.0, 1.5, 2.0, 1.0
def hands(item, stock):
    if item in stock: return .3
    c = R[item]['cost']
    if c: return CRAFT + sum(n * hands(i, stock) for i, n in c)
    return WOOD if item == 'Wood' else ORE if item.endswith('Ore') or item == 'Coal' else PICK
def pace(item):
    f = R[item]['feed']
    return max([R[item]['time']] + [n * pace(i) for i, n in f]) if f else 2.0
AFTER = [[], [], ['CopperOre'], ['Plate', 'Ingot', 'IronOre'], ['Coal'], ['Gear', 'Cable', 'Motor', 'Copper'], ['Plastic'], ['Silicon', 'Circuit', 'Computer'], ['NeuralChip']]   # what machines make by the end of each age
stock = set()
print(f'{"age":>5}{"topics":>8}{"by hand":>9}{"machines":>10}{"the step":>10}{"machines":>10}   minutes')
for era in range(1, LAST + 1):
    now = stock | set(AFTER[era])
    def cost(names, goods):
        need = {}
        for t in names:
            for i, n in T[t]['hand']: need[i] = need.get(i, 0) + n
        return sum(n * hands(i, goods) for i, n in need.items()) / 60, max([n * pace(i) for i, n in need.items() if i in goods] + [0]) / 60
    its = [t for t in order[era]]
    h, w = cost(its, stock); g, v = cost([t for t, r in T.items() if r['step'] and r['era'] == era], now)
    print(f'{era:5}{len(its):8}{h:9.0f}{w:10.0f}{g:10.0f}{v:10.0f}')
    stock = now
if bad: print(f'{len(bad)} wrong'); sys.exit(1)
print(f'{len(T)} topics, {len(BUILT)} things to build; each has its place, and every one can be reached')
