"""A rough estimate of how long each era takes, from the recipes in genesis_catalog.py. Not a measurement: a player who knows
what to do, one machine of each kind at its first mark. Goals and what is built for them are written down here by hand.
  python Tools/balance.py"""
import re, os
R = {}
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'genesis_catalog.py'), encoding='utf-8').read()
def add(key, names, group='Raw', costs='', station='', power=0, seconds=0, era=0, by='', feed='', time=0, gives='', page=0):
    p = lambda t: [(i, int(n)) for n, i in (x.split('*') for x in t.split())]
    R[key] = dict(cost=p(costs), feed=p(feed), time=time, by=by)
for line in re.findall(r"^add\(.*$", src, re.M): exec(line)
# seconds of a player's hands for one: a thing off the ground with the walk to it, a blow of the axe or the pick, a click
PICK, WOOD, ORE, CRAFT, PLACE, WALK = 2.0, 1.5, 2.0, 1.0, 10.0, 180.0
def hands(item, stock):
    if item in stock: return .3                       # out of a chest a machine fills
    c = R.get(item, {}).get('cost')
    if c: return CRAFT + sum(n * hands(i, stock) for i, n in c)
    return WOOD if item == 'Wood' else ORE if item.endswith('Ore') or item == 'Coal' else PICK
def pace(item):                                       # seconds for one from one line, its slowest machine, each kind once
    r = R.get(item, {})
    if not r.get('feed'): return 2.0                  # a miner
    return max([r['time']] + [n * pace(i) for i, n in r['feed']])
def lag(item): r = R.get(item, {}); return (r.get('time') or 2) + 8 + max([lag(i) for i, n in r.get('feed', [])] + [0])
P = 'Belt*%d Wire*%d'
ERAS = [  # name, made by hand, built, by machine
    ('Mesolithic', 'Rope*1 Axe*1 Wood*8', 'Campfire*1', ''),
    ('Neolithic', 'Pick*1', 'Bench*1 Base*1 Wall*3 Door*1 Roof*1 Bed*1 Kiln*1', ''),
    ('Copper Age', 'Copper*12 Cable*4', 'Windmill*1 Miner*1 Chest*1 Wire*1 Belt*1', 'CopperOre*60'),
    ('Iron Age', 'Ingot*7 Gear*2', 'Smelter*1 Press*1 Miner*1 Windmill*2 Chest*1 Belt*3 Wire*5 Pole*1', 'Plate*150'),
    ('Industrial Revolution', 'Concrete*8', 'Miner*1 Pump*1 CoalGen*1 Platform*4 Chest*1 Belt*2 Wire*3 Pipe*1', 'Coal*200'),
    ('Electric Age', '', 'Assembler*3 Battery*1 Smelter*1 Miner*1 Chest*3 Belt*7 Wire*7 Pole*2', 'Gear*120 Cable*200 Motor*60'),
    ('Oil Age', '', 'OilRig*2 Refinery*2 FuelGen*1 Chest*1 Pipe*4 Belt*1 Wire*6 Pole*2', 'Plastic*200'),
    ('Computer Age', '', 'Miner*1 Smelter*1 Assembler*2 Chest*2 Belt*8 Wire*6 Pole*2', 'Silicon*200 Circuit*200 Computer*40'),
    ('Artificial Intelligence', '', 'Assembler*1 Server*1 Chest*2 Belt*5 Wire*4 Tower*2 FuelGen*1', 'NeuralChip*80 Model*15')]
AFTER = [[], [], ['CopperOre'], ['Plate', 'Ingot', 'IronOre'], ['Coal'], ['Gear', 'Cable', 'Motor', 'Copper'], ['Plastic'], ['Silicon', 'Circuit', 'Computer'], []]
stock, total = set(), 0
parse = lambda t: [(a, int(b)) for a, b in (x.split('*') for x in t.split())]
print(f'{"era":26}{"hands":>7}{"wait":>7}{"about":>7}  minutes')
for (name, made, built, auto), new in zip(ERAS, AFTER):
    h = WALK + sum(n * hands(i, stock) for i, n in parse(made)) + sum(n * (hands(i, stock) + PLACE) for i, n in parse(built))
    w = max([n * pace(i) + lag(i) for i, n in parse(auto)] + [0])
    t = h + w * .6                                    # part of the wait is spent on the next thing
    total += t; stock |= set(new)
    print(f'{name:26}{h/60:7.0f}{w/60:7.0f}{t/60:7.0f}')
print(f'{"all":40}{total/60:7.0f}')
