"""Where a tree's trunk stands at chest height, and how thick it is there: the mesh is cut level, and a trunk is what comes out as a ring that closes.
Leaves are cards and never close; of several stems the thickest is the one that is felled, and where a bush of stems has none to speak of at the chest, the foot they
rise from counts. Plain Python, so that it runs in the editor and beside it."""
import math

LEVELS, FOOT = (110, 130, 150, 170, 200), (15, 25, 40, 55)


def rings(points, corners, z):
    """Closed outlines at height z: [(radius, x, y, how round)]. points: [(x, y, z)], corners: three indices for each triangle."""
    up, cut, at = {}, [], {}
    def find(a):
        while up.setdefault(a, a) != a: up[a] = up[up[a]]; a = up[a]
        return a
    def cross(a, b):
        """Where the edge meets the level; the same for both triangles that share it, also over a seam."""
        pa, pb = points[a], points[b]
        if (pa[2], pa[0], pa[1]) > (pb[2], pb[0], pb[1]): pa, pb = pb, pa
        t = (z - pa[2]) / (pb[2] - pa[2]); x, y = pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t
        key = (round(x * 20), round(y * 20)); at[key] = (x, y)
        return key
    for i in range(0, len(corners), 3):
        three = corners[i:i + 3]; above = [points[k][2] > z for k in three]
        if all(above) or not any(above): continue
        # The one that is alone on its side has both crossed edges; the direction follows the triangle's turning.
        one = next(k for k in range(3) if above.count(above[k]) == 1)
        p, q = cross(three[one], three[(one + 1) % 3]), cross(three[one], three[(one + 2) % 3])
        if p == q: continue
        if not above[one]: p, q = q, p
        cut.append((p, q)); up[find(p)] = find(q)
    parts = {}
    for p, q in cut: parts.setdefault(find(p), []).append((at[p], at[q]))
    out = []
    for lines in parts.values():
        round_ = sum(math.dist(p, q) for p, q in lines)
        if round_ < 12: continue
        gap = math.hypot(sum(q[0] - p[0] for p, q in lines), sum(q[1] - p[1] for p, q in lines))
        if gap > .12 * round_: continue
        cx = sum((p[0] + q[0]) / 2 * math.dist(p, q) for p, q in lines) / round_; cy = sum((p[1] + q[1]) / 2 * math.dist(p, q) for p, q in lines) / round_
        area = abs(sum((p[0] - cx) * (q[1] - cy) - (q[0] - cx) * (p[1] - cy) for p, q in lines)) / 2
        full = 4 * math.pi * area / round_ ** 2
        if full > .2: out.append((math.sqrt(area / math.pi), cx, cy, full))
    return out


def trunk(sections):
    """sections: [(points, corners)], in centimetres, feet at 0. The stem as (radius, x, y, levels it was found at) or None."""
    chest = stem(sections, LEVELS)
    if chest and (chest[0] >= 8 or math.hypot(chest[1], chest[2]) < 30): return chest
    foot = stem(sections, FOOT)
    return (min(max(foot[0], 8), 30), *foot[1:]) if foot and math.hypot(foot[1], foot[2]) < 60 else chest


def stem(sections, levels):
    found = {z: [r for s in sections for r in rings(*s, z) if 2.5 < r[0] < 260] for z in levels}
    every = [(r, z) for z in levels for r in found[z]]
    if not every: return None
    best = None
    for (r, x, y, _), z in every:
        # The same stem at the other levels: near by, it may lean.
        same = []
        for other in levels:
            near = [q for q in found[other] if math.hypot(q[1] - x, q[2] - y) < max(20, r * .8) + abs(other - z) * .6]
            if near: same.append(max(near))
        same.sort(); mid = same[len(same) // 2][0]
        score = mid * len(same)
        if best is None or score > best[0]:
            chest = min(same, key=lambda q: abs(q[0] - mid)); best = (score, mid, chest[1], chest[2], len(same))
    return best[1:]
