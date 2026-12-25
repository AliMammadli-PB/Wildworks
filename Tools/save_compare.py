"""Is every field that one version of the game reads out of a save still the same in another?

    python -I Tools/save_compare.py Saved_check/SaveGames 091 093

Reads the pairs <save>.091.txt and <save>.093.txt that -run=GenesisSaveTell has written. What only the second has is new and is
counted; what only the first has, or has otherwise, is told line by line. Ends with 1 if there is any such line.
"""
import collections
import pathlib
import re
import sys

folder, old, new = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]


def fields(path):
    return dict(line.split("=", 1) for line in path.read_text("utf-8").splitlines() if "=" in line)


pairs = differ = total = 0
kinds, added = collections.Counter(), collections.Counter()
for first in sorted(folder.glob(f"*.{old}.txt")):
    name = first.name[: -len(f".{old}.txt")]
    second = folder / f"{name}.{new}.txt"
    if not second.exists():
        print(f"MISSING {name}: not read by {new}")
        differ += 1
        continue
    a, b = fields(first), fields(second)
    pairs, total = pairs + 1, total + len(a)
    lines = [f"  {k}: {v} -> {b.get(k, 'GONE')}" for k, v in a.items() if b.get(k) != v]
    for k in a:
        if b.get(k) != a[k]:
            kinds[re.sub(r"\[\d+\]", "[]", k)] += 1
    for k in b.keys() - a.keys():
        added[re.sub(r"\[\d+\]", "[]", k)] += 1
    if lines:
        differ += 1
        print(f"DIFFERS {name}: {len(lines)} of {len(a)} fields")
        print("\n".join(lines[:40]))
print("by field:", dict(kinds) or "none")
print("new fields:", ", ".join(sorted(added)) or "none")
print(f"SAVE COMPARE: {pairs} saves, {total} fields of {old}, {differ} saves differ in {new}")
sys.exit(1 if differ else 0)
