"""Judges a first-person body's hands by numbers, for a character no AI may look at (docs/ASSET_LICENSES.md).
  UnrealEditor Wildworks.uproject /Game/Maps/AnimQA ... -genesis -gxtest -gxskip -gxkit -gxhands -wwshot=45     writes Saved/Hands
  python Tools/check_hands.py [folder]
Per stance: how deep each finger goes into the tool and how near it comes, how much of it lies over the handle (under 0.3 cm the handle comes through), how far round the handle the hand closes, what the
near plane cuts, and what else of the body is on screen. Camera space, cm: X ahead, Y right, Z up."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
NEAR = 10 / .75          # the near plane over the first-person scale (GenesisPose, MakeRig)
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
def winding(p, a, b, c):  # how many times the mesh goes round each point: over a half is inside
    out = np.zeros(len(p))
    for i in range(0, len(p), 200):
        q = p[i:i+200, None]; A, B, C = a[None]-q, b[None]-q, c[None]-q
        la, lb, lc = (np.linalg.norm(x, axis=2) for x in (A, B, C))
        num = np.einsum('ijk,ijk->ij', A, np.cross(B, C))
        den = la*lb*lc + (A*B).sum(2)*lc + (B*C).sum(2)*la + (C*A).sum(2)*lb
        out[i:i+200] = np.arctan2(num, den).sum(1) / (2*np.pi)
    return np.abs(out)
def surface(a, b, c, step=.25):  # points all over the triangles, for distances
    n = np.clip(np.ceil(np.maximum(np.linalg.norm(b-a, axis=1), np.linalg.norm(c-a, axis=1))/step), 1, 40).astype(int)
    pts = []
    for k in np.unique(n):
        s = n == k
        for i in range(k+1):
            for j in range(k+1-i): pts.append(a[s] + (b[s]-a[s])*i/k + (c[s]-a[s])*j/k)
    return np.concatenate(pts)
for f in sorted(Path(sys.argv[1] if len(sys.argv) > 1 else 'Saved/Hands').glob('*.json')):
    d = json.loads(f.read_text())
    v = np.array(d['verts']).reshape(-1, 5); p, bone, mat = v[:, :3], v[:, 3].astype(int), v[:, 4].astype(int)
    for side, (back, thumb, turned) in zip('rl', d.get('wrist', [])):  # what the pose asks of the wrist, against what a person's can do (GenesisArms.cpp, Within)
        ok = -62 <= back <= 60 and -46 <= thumb <= 21 and -90 <= turned <= 90
        print(f"{f.stem} {side}: wrist folded {back:.0f}, to the thumb {thumb:.0f}, forearm turned {turned:.0f} deg{'' if ok else '  NO WRIST DOES THIS'}")
    names = [b[0] for b in d['bones']]; at = {b[0]: np.array(b[1:]) for b in d['bones']}
    of = np.array(names)[bone]; tri = np.array(d['tris']).reshape(-1, 3)
    bad = [s for s in d['slots'] if s[1] in ('None', 'WorldGridMaterial', 'DefaultMaterial')]
    print(f"\n{f.stem}: hands r {at['hand_r'].round(1)} l {at['hand_l'].round(1)}{'  LEFT AND RIGHT CROSSED' if at['hand_r'][1] < at['hand_l'][1] else ''}{f'  EMPTY SLOTS {bad}' if bad else ''}")
    seen = (p[:, 0] > NEAR) & (np.abs(p[:, 1]) < p[:, 0]) & (np.abs(p[:, 2]) < p[:, 0]*9/16)
    arm = np.array([n.startswith(('hand', 'lowerarm', 'upperarm', 'wrist') + FINGERS) or '_metacarpal' in n for n in of])
    for side in 'rl':
        h = np.array([n.endswith('_'+side) for n in of]) & arm
        fore = h & np.array([n.startswith('lowerarm') for n in of]); hand = h & ~fore & ~np.array([n.startswith('upperarm') for n in of])
        print(f"  {side}: on screen hand {seen[hand].mean()*100:.0f}% forearm {seen[fore].mean()*100 if fore.any() else 0:.0f}%, nearest hand {p[hand, 0].min():.1f} forearm {p[fore, 0].min() if fore.any() else 0:.1f}")
    x = p[tri]; cut = (x[:, :, 0].min(1) < NEAR) & (x[:, :, 0].max(1) > NEAR)
    mid = x.mean(1); cut &= (np.abs(mid[:, 1]) < NEAR*1.05) & (np.abs(mid[:, 2]) < NEAR*.6)
    tally = lambda mask: {k: int(n) for k, n in zip(*np.unique(of[mask], return_counts=True))}
    if cut.any(): print('  near plane cuts on screen:', int(cut.sum()), 'triangles', tally(tri[cut][:, 0]))
    rest = seen & ~arm
    if rest.any():
        far = min(at['hand_r'][0], at['hand_l'][0]); print(f"  other parts on screen: {tally(rest)}; nearest {p[rest, 0].min():.1f}, highest {np.degrees(np.arctan2(p[rest, 2], p[rest, 0])).max():.0f} deg; materials {sorted({d['slots'][m][0] for m in mat[rest]})}; before the hands {int((rest & (p[:, 0] < far)).sum())}")
    if not d['tool']: continue
    t = np.array(d['tool']).reshape(-1, 3); a, b, c = (t[np.array(d['faces']).reshape(-1, 3)[:, k]] for k in range(3))
    pts = surface(a, b, c); tree = cKDTree(pts); axis = np.array(d['shaft'])
    for side, g in zip('rl', np.array(d['grip'])):
        along = (pts-g) @ axis; ring = np.abs(along) < 5; off = (pts-g) - np.outer(along, axis); r = np.linalg.norm(off[ring], axis=1)
        if not len(r): print(f'  {side} holds nothing'); continue   # one-handed: the other hangs
        line = f"  {side} grip, handle radius {np.percentile(r, 5):.1f}-{np.percentile(r, 95):.1f}:"
        u = np.cross(axis, [1., 0, 0]); u /= np.linalg.norm(u); w = np.cross(axis, u); arc = []; turn = (np.degrees(np.arctan2(off[ring] @ w, off[ring] @ u)) // 12).astype(int) % 30
        back = f'  {side} how high the outer skin stands over the handle at the thinnest, cm:'
        for name in FINGERS + ('hand',):
            m = np.array([n.startswith(name) and n.endswith('_'+side) for n in of]); q = p[m]
            if not len(q): continue
            dist, _ = tree.query(q); close = dist < 3; inside = np.zeros(len(q), bool)
            if close.any(): inside[close] = winding(q[close], a, b, c) > .5
            line += f" {name} {('in %.1f (%d%%)' % (dist[inside].max(), inside.mean()*100)) if inside.any() else 'gap %.1f' % dist.min()}"
            t3 = tri[m[tri].all(1) & ~np.char.endswith(of[tri[:, 0]], '_metacarpal_'+side)]   # the finger itself: how high it stands over the handle all the way round it
            if name != 'hand' and len(t3):
                q3 = surface(*(p[t3[:, k]] for k in range(3))) - g; up = np.linalg.norm(q3 - np.outer(q3 @ axis, axis), axis=1); at3 = (np.degrees(np.arctan2(q3 @ w, q3 @ u)) // 12).astype(int) % 30
                top = np.array([up[at3 == k].max(initial=0) for k in range(30)]); wood = np.array([r[turn == k].max(initial=0) for k in range(30)])
                there = (top > .75*wood) & (wood > 0); inner = np.all([np.roll(there, k) for k in range(-2, 3)], axis=0)   # its two ends are rounded off
                if inner.any(): least = (top - wood)[inner].min(); back += f" {name} {least:.1f}{'' if least >= .3 else ' COMES THROUGH'}"
            touch = q[dist < .8] - g; arc += list(np.degrees(np.arctan2(touch @ w, touch @ u)))
        print(back)
        z = np.sort(np.array(arc)); gap = np.diff(np.append(z, z[0]+360)).max() if len(z) else 360
        print(line + f"; closed {360-gap:.0f} of 360 deg")
