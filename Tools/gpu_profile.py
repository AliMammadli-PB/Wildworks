"""Prints the costliest GPU passes of the last ProfileGPU dump in a game log: python3 Tools/gpu_profile.py <log> [rows]"""
import re, sys; sys.stdout.reconfigure(encoding='utf-8')
L = open(sys.argv[1], encoding='utf-8', errors='replace').read().split('\n')
at = [i for i, l in enumerate(L) if 'GPU Profile for Frame' in l]
if not at: sys.exit('no GPU profile in ' + sys.argv[1])
rows = []
for l in L[at[-1]:]:
    p = l.split('┃')
    if len(p) < 4: continue
    ex, inc = re.search(r'([\d.]+) ms', p[1]), re.search(r'([\d.]+) ms', p[2])
    if ex: rows.append((float(ex.group(1)), float(inc.group(1)), (len(p[3]) - len(p[3].lstrip())) // 3, p[3].strip()[:46]))
scene = next(d for e, i, d, n in rows if n == 'Scene')
print('   frame %.0f ms; passes one level under Scene:' % rows[0][1])
top = sorted((r for r in rows if r[2] == scene + 1), key=lambda r: -r[1])[:int(sys.argv[2]) if len(sys.argv) > 2 else 9]
print('   ' + '   '.join('%s %.1f' % (n, i) for e, i, d, n in top))
