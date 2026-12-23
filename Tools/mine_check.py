"""Looks through the mine's plan in Source/Wildworks/GenesisMine.cpp without the engine: no two pieces in one cell, every opening meets another one, and every
piece can be walked to from the shaft. Which sides a piece opens to is said in Art/genesis/found/models.json.
  python3 Tools/mine_check.py"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
text = (ROOT / 'Source/Wildworks/GenesisMine.cpp').read_text(encoding='utf-8'); kinds = json.loads((ROOT / 'Art/genesis/found/models.json').read_text(encoding='utf-8'))
WAYS = {'-X': (-1, 0), '+X': (1, 0), '-Y': (0, 1), '+Y': (0, -1)}   # the notes are in Blender's axes, the plan in the game's: Y runs the other way
def ways(name):
    note = kinds[name]['note']
    return list(WAYS) if 'all four sides' in note or 'each side' in note else re.findall(r'[-+][XY]', re.search(r'opens to ([^;]*)', note)[1])
def turned(v, n):
    for _ in range(n % 4): v = (-v[1], v[0])   # X to Y
    return v
cells, doors, bad = {}, {}, []
for name, x, y, turn in re.findall(r'\{TEXT\("(\w+)"\),(-?\d+),(-?\d+),(\d),[\w|]+\}', text):
    x, y, turn = int(x), int(y), int(turn); r = 1 if name == 'MineRoom' else 0
    for i in range(x - r, x + r + 1):
        for j in range(y - r, y + r + 1):
            if (i, j) in cells: bad.append(f'{name} and {cells[i, j]} in one cell {i},{j}')
            cells[i, j] = f'{name} {x},{y}'
    for w in ways(name): dx, dy = turned(WAYS[w], turn); doors[(x + dx * r, y + dy * r, dx, dy)] = f'{name} {x},{y}'
for (x, y, dx, dy), name in doors.items():
    if (x + dx, y + dy, -dx, -dy) not in doors: bad.append(f'{name} opens into the rock at {x + dx},{y + dy}')
near = {}
for (x, y, dx, dy), name in doors.items(): near.setdefault(name, set()).add(cells.get((x + dx, y + dy)))
seen, todo = set(), ['MineShaft 0,0']
while todo:
    n = todo.pop()
    if n and n not in seen: seen.add(n); todo += near.get(n, ())
bad += [f'{n} cannot be reached' for n in set(cells.values()) - seen]
print('\n'.join(bad) or f'mine ok: {len(set(cells.values()))} pieces, {len(doors)} openings'); sys.exit(bool(bad))
