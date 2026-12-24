"""How smoothly a whole play ran, from the frames.csv that -wwframes writes: python3 Tools/frames.py <frames.csv> [seconds of loading to leave out, 20]
Every map that was opened is a part of its own. The last minute at most is missing: the file is written once a minute."""
import sys
skip = float(sys.argv[2]) if len(sys.argv) > 2 else 20
parts = []
for l in open(sys.argv[1], encoding='utf-8'):
    if l.startswith('#'): parts.append((l[1:].strip(), [])); continue
    p = l.rstrip('\n').split(',', 2)
    if parts and len(p) > 1: parts[-1][1].append((float(p[0]), float(p[1]), p[2] if len(p) > 2 else ''))
for name, rows in parts:
    rows = [r for r in rows if r[0] > skip]
    if len(rows) < 100: print(f'{name}: too short'); continue
    ms = sorted(r[1] for r in rows); worst = ms[-(len(ms) // 100):]
    print(f'{name}: {(rows[-1][0] - rows[0][0]) / 60:.1f} min, average {1000 * len(ms) / sum(ms):.0f} FPS, 1% low {1000 * len(worst) / sum(worst):.0f}, longest frame {ms[-1]:.0f} ms, over 100 ms: {sum(m > 100 for m in ms)}')
    for t, m, at in sorted(rows, key=lambda r: -r[1])[:15]:
        if m > 50: print(f'   {int(t) // 60}:{int(t) % 60:02d}  {m:.0f} ms  {at}')
