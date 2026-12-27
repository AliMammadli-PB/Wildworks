"""The player's own house, the first he builds: one room of hewn timbers with clay between them, a porch under the same roof, a hearth under a clay pipe that waits for his kiln.
  python Art/blender/homestead.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb.
PlayerHouse: the origin is in the middle of the room, the floor's top at 0, the door to +X; the ground lies about 45 below, the stones go down to -125. PlayerHousePanes: its glass, same
origin. PlayerHouseDoor: the leaf, its origin at the foot of its hinge; shut it stands at DOOR in the house and reaches to +Y, it swings outwards. The room is empty on purpose: bed,
bench, chest and kiln are the player's (the kiln stands at KILN, its mouth to +X). Our own shapes under CC0 photographs. X forward, Y left, Z up, centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lakehouse import *
import lakehouse as lake
pieces.clear()

HX, HY, TOP, RISE = 240., 320., 240., 186.       # the middle of the walls; their height; what the roof rises from there to its ridge
THICK, LAY, GAP = 17., 24., 1.6                  # a timber, one course, the joint
FRONT, FALL, BACK_, SIDE_ = 196., 44., 58., 52.  # how far the roof goes out over the porch and falls on that way; how far it hangs over behind and at the gables
DOORWAY = (-52., 52., -2., 216.); DOOR = (HX + 3, -47.5, 0); KILN = (-150, 150, 5)
WINDOWS = [(1, HX, (122., 222., 96., 192.)), (1, HX, (-222., -122., 96., 192.)), (1, -HX, (-216., -116., 96., 192.)), (0, HY, (-28., 72., 84., 180.)), (0, -HY, (-50., 50., 84., 180.))]   # their feet and tops lie in joints
WOOD['Hewn'] = ('brown_planks_03', False, P2, 200, (1.42, 1.16, .88), .16); WOOD['Fresh'] = ('brown_planks_03', False, P2, 200, (1.46, 1.22, .95), .16); WOOD['Deck'] = ('weathered_brown_planks', True, P1, 200, (1.18, 1.06, .92), .35)
WOOD['Split'] = ('weathered_brown_planks', True, P1, 200, (.98, .84, .70), .35)
clay_ = lambda: once('housedaub', lambda: ph('concrete_floor_02', (1.22, 1.06, .84), .1))

def hewn(a, b, w, t, face, kind='Hewn', seed=None, wave=.55): # a timber squared with the axe: nearly straight, its faces a little hollow from stroke to stroke
    a, b, up = Vector(a), Vector(b), Vector(face).normalized(); way = (b - a).normalized(); L = (b - a).length; side = up.cross(way).normalized(); up = way.cross(side); _, along, cuts_, tile, _, _ = WOOD[kind]
    i = random.randrange(len(cuts_) - 1); c0, c1 = cuts_[i] + .006, cuts_[i + 1] - .006; u0 = random.random(); s_ = random.uniform(0, 99); n = max(2, round(L / 17)); bev = 1.5; per = 2 * (w + t); V, F, uv = [], [], []
    ring = [(-w / 2 + bev, -t / 2), (w / 2 - bev, -t / 2), (w / 2, -t / 2 + bev), (w / 2, t / 2 - bev), (w / 2 - bev, t / 2), (-w / 2 + bev, t / 2), (-w / 2, t / 2 - bev), (-w / 2, -t / 2 + bev)]; q = [0, w - 2 * bev, w, w + t - 2 * bev, w + t, w * 2 + t - 2 * bev, w * 2 + t, w * 2 + 2 * t - 2 * bev, per]
    for k in range(n + 1):
        l = L * k / n; c = a + way * l + side * .8 * noise.noise(Vector((l / 130, s_, 0))) + up * .8 * noise.noise(Vector((l / 130, s_, 9)))
        for j, (x, y) in enumerate(ring): g = wave * noise.noise(Vector((l / 19, s_ + j // 2 * 3.7, j % 2 * .4))); V.append(c + side * x * (1 + g / w * 1.2) + up * y * (1 + g / t * 2))
    def tex(l, v): v = v / (w + t); v = v if v <= 1 else 2 - v; v = c0 + (c1 - c0) * v; return (u0 + l / tile, 1 - v) if along else (v, u0 + l / tile)
    for k in range(n):
        for j in range(8): m = (j + 1) % 8; F.append((k * 8 + j, k * 8 + m, k * 8 + 8 + m, k * 8 + 8 + j)); uv.append([tex(L * k / n, q[j]), tex(L * k / n, q[j + 1]), tex(L * (k + 1) / n, q[j + 1]), tex(L * (k + 1) / n, q[j])])
    for r0 in (0, n * 8): f = tuple(range(r0, r0 + 8)); F.append(f if r0 else f[::-1]); at = endmap(); m_ = max(w, t); p = [at(x / m_, y / m_) for x, y in ring]; uv.append(p if r0 else p[::-1])
    o = shape('hewn', V, F, wood(kind), uv); o.data.materials.append(endgrain()); [setattr(f, 'material_index', 1) for f in o.data.polygons[-2:]]; return o
endgrain = lambda: once('endgrain', lambda: cutend((1.36, 1.24, 1.08)))

WALL = hewn      # what a wall is laid of: the big house has its own
def smear(p, q): # clay pushed into a joint and drawn off with the thumb; it has shrunk from the wood in places
    p, q = Vector(p), Vector(q); L = (q - p).length; w = (q - p).normalized(); at = 0.
    while at < L - 4: l = min(L - at, rnd(60, 170)); n = max(2, int(l / 11)); pipe([p + w * (at + l * i / n) + Vector((0, 0, rnd(-.4, .4))) for i in range(n + 1)], lambda t: 2.7 * min(1, .6 + 6 * t, .6 + 6 * (1 - t)), clay_(), 8, (.12, 110), lumps=.10); at += l + rnd(-.5, .7)
def timbers(along, at, lo, hi, holes, up): # hewn timbers one on the other, their ends crossing at the corners; clay in the joints, inside and out
    put_ = lambda u, z, d=0.: (at + d, u, z) if along else (u, at + d, z); face = (1, 0, 0) if along else (0, 1, 0); k = 0
    def bits(z, h, a, b):
        got = []
        for p, q, f, t in sorted(holes):
            if f - h < z < t + h: got.append((a, p)); a = q
        return [(p, q) for p, q in got + [(a, b)] if q - p > 6]
    while (z := -12 + up + k * LAY) < TOP + 2:
        e = 25 if along or z < TOP - 20 else 2      # the last course ends under the roof
        [WALL(put_(p, z), put_(q, z), LAY - GAP, THICK * rnd(.96, 1.05), face) for p, q in bits(z, LAY / 2 - 2, lo - e - rnd(0, 4), hi + e + rnd(0, 4))]
        if z + LAY < TOP + 2: [smear(put_(p, z + LAY / 2, s * (THICK / 2 - 1.9)), put_(q, z + LAY / 2, s * (THICK / 2 - 1.9))) for p, q in bits(z + LAY / 2, 2, lo + 8, hi - 8) for s in (-1, 1)]
        k += 1
    round_wall(along, (at - 3, at + 3), lo, hi, sorted(holes), (-20, TOP + 6), clay_())

def roof_at(x): # the lower side of the roof's boards
    return TOP + 14 + (RISE * (1 - abs(x) / HX) if x <= HX else -FALL * (x - HX) / FRONT)
def slope(lo, hi, rows, out=1.6): # one plane of the roof from its lower edge to its upper one, both (x, z). out: where its barge boards hang, each plane its own, for they cross
    ya, yb = -HY - SIDE_, HY + SIDE_; a, b = Vector((lo[0], 0, lo[1])), Vector((hi[0], 0, hi[1])); way = (b - a).normalized(); L = (b - a).length; up_ = Vector((-way.z, 0, way.x)); up_ = up_ if up_.z > 0 else -up_; at = lambda u, y, h: a + way * u + Vector((0, y, 0)) + up_ * h
    for i in range(10): y = ya + 12 + (yb - ya - 24) * i / 9; hewn(at(3, y, -7), at(L - 2, y, -7), 9, 12, up_, 'Hewn', wave=.3)
    for u, d in widths(0, L, 23): board(at(u, ya, .9), at(u, yb, .9), d - .5, 2.6, up_, 'Fresh', .3, .15)
    q = [at(.5, ya + 1, 2.7), at(.5, yb - 1, 2.7), at(L, yb - 1, 2.7), at(L, ya + 1, 2.7)]; n_ = (q[1] - q[0]).cross(q[2] - q[0]).dot(up_) > 0; solid(q + [v - up_ * .4 for v in q], [(0, 1, 2, 3), (7, 6, 5, 4)] if n_ else [(3, 2, 1, 0), (4, 5, 6, 7)], once('felt', lambda: flat('BarkFelt', (.05, .042, .034), .95)))
    d = L / rows
    for r in range(rows + 1):
        y = ya - rnd(0, 8)
        while y < yb:
            w = rnd(11, 20); p, q = max(ya, y), min(yb, y + w); y += w + .4; e = max(-7, -7 + r * d + rnd(-1.4, .7)); t = min(L, e + d * 1.6)
            if q - p < 3 or t - e < 6 or e > L - 3: continue
            board(at(e, (p + q) / 2, 5.8 + rnd(0, .4)), at(t, (p + q) / 2, 3.5), q - p, 1.7, up_, 'Split', .3, .4)
    for s, y in ((-1, ya), (1, yb)): board(at(-7, y + s * out, -4), at(L + 9, y + s * out, -4), 3.2, 19, up_, 'Fresh', .5, .1) # the barge boards
    return at, up_

def stones(a, b, r, heights=(22, 17, 24, 19, 23)): # field stones laid dry under the walls; from -20 down
    a, b = Vector((*a, 0)), Vector((*b, 0)); L = (b - a).length; w = (b - a).normalized(); out = Vector((w.y, -w.x, 0)); z = -20.
    for h in heights:
        u = -14 + r.uniform(-9, 0)
        while u < L + 10:
            l = r.choice((24, 32, 41, 50, 62)) * r.uniform(.85, 1.15); fieldstone(a + w * (u + l / 2) + out * r.uniform(-2, 3) + Vector((0, 0, z - h / 2 + r.uniform(-1.5, 1.5))), w, out, l * .55, 15, h * .58 * r.uniform(.92, 1.1), r); u += l
        z -= h

@piece('PlayerHouse')
def f():
    r = random.Random(8); c = ((HX, -HY), (HX, HY), (-HX, HY), (-HX, -HY)); [stones(c[i], c[(i + 1) % 4], r) for i in range(4)]
    box((0, 0, -72), (2 * HX - 14, 2 * HY - 14, 100), black_())
    for along, at in ((1, HX), (1, -HX), (0, HY), (0, -HY)):
        h = HY if along else HX; timbers(along, at, -h, h, [w[2] for w in WINDOWS if w[:2] == (along, at)] + ([DOORWAY] if (along, at) == (1, HX) else []), 0 if along else LAY / 2)
    for along, at, hole in WINDOWS: window(along, at, hole)
    casing(1, HX, (DOORWAY[0], DOORWAY[1], 0, DOORWAY[3])); board((HX, -52, .6), (HX, 52, .6), 32, 4, (0, 0, 1), 'Beam', .8, .1)
    for y, hole in ((1, WINDOWS[0][2]), (1, WINDOWS[1][2])): # shutters, open against the wall
        for e, s in ((hole[0], -1), (hole[1], 1)):
            m = e + s * 28; [board((HX + 11.5, m + (i - 1) * 16, hole[2] + 1), (HX + 11.5, m + (i - 1) * 16, hole[3] + 1), 15.6, 2.8, (1, 0, 0), 'Fresh', .4, .2) for i in range(3)]
            for z in (hole[2] + 16, hole[3] - 14): board((HX + 13.9, m - 22, z), (HX + 13.9, m + 22, z), 9, 2.2, (1, 0, 0), 'Beam', .4, 0); box((HX + 15.3, e + s * 14, z), (.7, 30, 3.6), bare()); rod((HX + 14.4, e + s * 1.5, z - 4), (HX + 14.4, e + s * 1.5, z + 4), 1.3, bare(), 8); [bolt((HX + 15.6, e + s * k, z), (1, 0, 0), .8) for k in (8, 17, 26)]
    # the floor, the beams over the room, the ridge on its posts, the wall plates
    for y, d in widths(-HY + 7, HY - 7, 23):
        m = rnd(-60, 60) if random.random() < .6 else None
        for p, q in (((-HX + 7, m - .2), (m + .2, HX - 7)) if m is not None else ((-HX + 7, HX - 7),)): board((p, y, -2.5), (q, y, -2.5), d - .4, 5, (0, 0, 1), 'Fresh', .5, .12); [nail((x, y + e * d * .27, -.1), (0, 0, 1), .55) for x in (p + 6, q - 6) for e in (-1, 1)]
    ridge_ = roof_at(0) - 20
    for y in (-HY + 4, -107, 107, HY - 4): hewn((-HX - 9, y, TOP + 3), (HX + 9, y, TOP + 3), 19, 17, (0, 1, 0)); hewn((0, y, TOP + 12), (0, y, ridge_ - 6), 15, 15, (0, 1, 0)); [hewn((s * 78, y, TOP + 12), (s * 4, y, ridge_ - 36), 11, 11, (0, 1, 0), wave=.3) for s in (-1, 1)]
    hewn((0, -HY - 44, ridge_ + 2), (0, HY + 44, ridge_ + 2), 18, 16, (0, 0, 1)); [hewn((s * HX, -HY - 44, TOP + 5), (s * HX, HY + 44, TOP + 5), 15, 17, (0, 0, 1)) for s in (-1, 1)]
    for y, g in ((-HY, -1), (HY, 1)): # the gables: upright boards, a batten over each joint
        C = widths(-HX - 6, HX + 6, 21)
        for x, d in C:
            t = max(roof_at(min(HX, x - d / 2)), roof_at(min(HX, x + d / 2)))
            if t < TOP + 12: continue
            o = board((x, y + g * rnd(6, 6.6), TOP - 2), (x, y + g * 6.3, t + 2), d - .3, 3.2, (0, 1, 0), 'Fresh', .4, .15); [setattr(v.co, 'z', min(v.co.z, (roof_at(min(HX, v.co.x * 100)) - .3) * .01)) for v in o.data.vertices]
        for x, d in C[:-1]: e = x + d / 2; roof_at(e) > TOP + 26 and board((e, y + g * 8.8, TOP - 2), (e, y + g * 8.8, roof_at(e) - 2), 5, 2, (0, 1, 0), 'Beam', .35, .05)
        hewn((-HX - 2, y + g * 9, TOP + 1), (HX + 2, y + g * 9, TOP + 1), 13, 5, (0, 1, 0), wave=.2)
    # the roof: steep over the room, flatter over the porch
    at, up_ = slope((HX, roof_at(HX)), (0, roof_at(0)), 14); at2, up2 = slope((HX + FRONT, roof_at(HX + FRONT)), (HX, roof_at(HX) + .2), 9, 2.3); k = RISE / HX; at3, up3 = slope((-HX - BACK_, TOP + 14 - k * BACK_), (0, roof_at(0)), 17, 2.0)
    for s in (-1, 1): board((s * 7, -HY - SIDE_ - 2, roof_at(0) + 5.2), (s * 7, HY + SIDE_ + 2, roof_at(0) + 5.2), 21, 2.8, Vector((s * k, 0, 1)), 'Beam', .5, .1)
    g = random.Random(4) # a little moss on the shaded side only: the house is new
    for _ in range(120): u, y = 330 * g.random() ** 2, g.uniform(-HY - 40, HY + 40); u < 330 and clump(at3(u + 2, y, 6.6), (at3(1, 0, 0) - at3(0, 0, 0)).normalized(), Vector((0, -1, 0)), g.uniform(1.5, 3.6), g.uniform(.6, 1.4), g)
    porch_(r); hearth(r); room()

STEP = 16.     # from one tread of the porch steps to the next
def porch_(r):
    e = -12.; x0, x1 = HX + 13, HX + 178; n = 10
    for i in range(n): x = x0 + (x1 - x0) * (i + .5) / n; m = rnd(-150, 150); [board((x, p, e - 2.4), (x, q, e - 2.4), (x1 - x0) / n - .6, 4.8, (0, 0, 1), 'Deck', .5, .3) for p, q in ((-HY - 12, m - .2), (m + .2, HY + 12))]
    for y in (-HY, -160, 0, 160, HY): hewn((HX + 8, y, e - 12), (x1 + 2, y, e - 12), 14, 13, (0, 0, 1))
    hewn((x1 - 5, -HY - 14, e - 13), (x1 - 5, HY + 14, e - 13), 17, 14, (1, 0, 0)); px = HX + 164; pt = roof_at(px) - 15
    for y in (-HY + 2, -78, 78, HY - 2):
        for q in range(4): fieldstone(Vector((px, y, -44 - q * 21)), Vector((1, 0, 0)), Vector((0, 1, 0)), 21 + q * 1.5, 20 + q * 1.5, 13, r)
        hewn((px, y, e), (px, y, pt - 6), 14, 14, (1, 0, 0)); hewn((HX - 4, y, TOP - 3), (px + 14, y, pt - 2), 12, 12, (0, 0, 1), wave=.3)
        for s in (-1, 1):
            if abs(y + s * 46) < HY + 6: hewn((px, y + s * 3, pt - 52), (px, y + s * 46, pt - 8), 9, 8, (1, 0, 0), wave=.3)
    hewn((px, -HY - 44, pt - 3), (px, HY + 44, pt - 3), 15, 14, (1, 0, 0))
    rail_ = [((px, s * 85), (px, s * (HY - 9))) for s in (-1, 1)] + [((HX + 12, s * (HY - 2)), (px - 7, s * (HY - 2))) for s in (-1, 1)]
    for a, b in rail_:
        a, b = Vector((*a, 0)), Vector((*b, 0)); w = (b - a).normalized(); f_ = (w.y, -w.x, 0); hewn(a + Vector((0, 0, 76)), b + Vector((0, 0, 76)), 9, 9, f_, wave=.3); hewn(a + Vector((0, 0, 4)), b + Vector((0, 0, 4)), 8, 7, f_, wave=.3); n = round((b - a).length / 19)
        for i in range(1, n): p = a + (b - a) * i / n; pipe([p + Vector((0, 0, 6)), p + Vector((rnd(-.8, .8), rnd(-.8, .8), 40)), p + Vector((0, 0, 73))], lambda t: 2.3 - .3 * t, peel(random.randrange(4)), 9, (.4, 120), ends=cut_(), lumps=.05)
    for i in range(3): z = e - STEP * (i + 1); board((x1 + 14 + i * 30, -62, z - 2.6), (x1 + 14 + i * 30, 62, z - 2.6), 31, 5.2, (0, 0, 1), 'Deck', .7, .3)
    for s in (-1, 1): hewn((x1 - 2, s * 56, e - 14), (x1 + 92, s * 56, e - 64), 17, 7, (0, s, 0), wave=.3)
    # a bench under one window, split wood under the other
    y0, y1 = 118, 236; [board((HX + 24 + i * 15.4, y0, 32), (HX + 24 + i * 15.4, y1, 32), 15, 4.4, (0, 0, 1), 'Fresh', .7, .2) for i in range(2)]; [hewn((HX + 18, y, e + 10), (HX + 46, y, e + 10), 9, 9, (0, 0, 1), wave=.2) or [hewn((HX + 18 + d, y, e), (HX + 18 + d, y, 30), 8, 8, (1, 0, 0), wave=.2) for d in (3, 25)] for y in (y0 + 14, y1 - 14)]
    for row in range(5):
        for i in range(12 - row % 2): firewood(Vector((HX + 34, -240 + (row % 2) * 6 + i * 12.2 + rnd(-.8, .8), e + 6.4 + 10.4 * row)))
    for y in (-251, -96): hewn((HX + 34, y, e), (HX + 34, y, 52), 7, 7, (1, 0, 0), wave=.2)
def firewood(p, l=21, r_=6.9): # one split piece, along X
    a = rnd(0, 6.3); V = [p + Vector((x, cos(a + q) * r_ * k, sin(a + q) * r_ * .92 * k)) for x in (-l + rnd(-2, 2), l + rnd(-2, 2)) for q, k in ((0, 1), (1.0, .96), (2.1, 1), (4.1, .62))]; m = peel(random.randrange(4)); solid(V, [(0, 1, 5, 4), (1, 2, 6, 5)], m, 120); solid(V, [(2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0), (4, 5, 6, 7)], cut_(), 90)

def hearth(r): # flat stones for the kiln to stand on, a hood of clay over them that takes its smoke, a chimney of field stones
    y0, x0, x1, w = KILN[1], -HX + 10, -54., 92.; u = x0
    while u < x1 - 8:
        d = min(x1 - u, rnd(38, 52)); v = y0 - w
        while v < y0 + w - 8: l = min(y0 + w - v, rnd(40, 66)); l = y0 + w - v if y0 + w - v - l < 18 else l; soften(box((u + d / 2, v + l / 2, 1.4), (d - 1.4, l - 1.4, 7.), once('hearth', lambda: ph('castle_wall_slates', (.74, .71, .66), .3))), 1.1); v += l
        u += d
    # a pipe of burnt clay from the kiln straight up: through a slab that lies on two timbers from beam to gable, inside a chimney of field stones, and out of its top
    cx, cs, sl = KILN[0], 31., 262.
    for s in (-1, 1): hewn((cx + s * 31, 99, sl - 7), (cx + s * 31, HY + 3, sl - 7), 13, 14, (0, 0, 1))
    holed((cx, y0), 41, 16.5, sl, sl + 8, once('slab', lambda: ph('castle_wall_slates', (.80, .76, .70), .3))); turned((cx, y0, sl - 2.4), [(16.2, 0), (20.5, .4), (21.5, 1.6), (20.5, 3.2)], clay_(), n=28)      # clay pressed round the pipe where it goes through
    z = sl + 8; q = 0
    while z < roof_at(0) + 46:
        h = r.uniform(15, 20)
        for i in range(4):
            w_, o_ = ((Vector((1, 0, 0)), Vector((0, -1, 0))), (Vector((0, 1, 0)), Vector((1, 0, 0))), (Vector((-1, 0, 0)), Vector((0, 1, 0))), (Vector((0, -1, 0)), Vector((-1, 0, 0))))[i]; m = r.uniform(-9, 9) + (8 if q % 2 else -8)
            for a, b in ((-cs - (6 if q % 2 else -6), m), (m, cs + (-6 if q % 2 else 6))): fieldstone(Vector((cx, y0, z + h / 2)) + o_ * (cs - 5) + w_ * (a + b) / 2, w_, o_, (b - a) * .54, 12, h * .57, r)
        z += h; q += 1
    holed((cx, y0), cs + 1.5, 16.5, sl + 7, z - 3, clay_())      # clay between the stones
    n = 28; crown = [[Vector((cx + cos(a) * R * k, y0 + sin(a) * R * k, z + h + .5 * noise.noise(Vector((cos(a) * 2, sin(a) * 2, h))))) for a in [2 * pi * i / n for i in range(n)] for k in [1 if R < 20 else min(1.3, 1 / max(abs(cos(a)), abs(sin(a))))]] for R, h in ((cs + 1, -6), (cs, 0), (24., 3.4), (15., 5.6))]      # sloped off to the sides, so that rain runs away from the pot
    V = [v for ring in crown for v in ring]; F = [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for k in range(3) for i in range(n)]; o = shape('crown', V, F, clay_(), [[((V[v].x + V[v].z) / 150, V[v].y / 150) for v in f] for f in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
    flue(cx, y0, KILN[2] + 143, z + 27)
    c = cs + 7; q = [Vector((cx + a * c, y0 + b * c, roof_at(cx + a * c) + 11)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]; Q = [u.lerp(v, i / 7) for u, v in zip(q, q[1:]) for i in range(7)] + [q[-1]]; pipe(Q, 7.5, clay_(), 12, (.4, 120), lumps=.16)      # and round its foot, so that no rain runs in
    print(f'WW mouth of the flue: {cx:.0f} {y0:.0f} {z + 27:.1f}', flush=True)
def holed(at, half, R, z0, z1, mat, n=32): # a square block with a round hole through it
    A = [2 * pi * i / n + pi / 4 for i in range(n)]; out = [(cos(a) * k, sin(a) * k) for a in A for k in [half / max(abs(cos(a)), abs(sin(a)))]]; in_ = [(cos(a) * R, sin(a) * R) for a in A]
    V = [Vector((at[0] + x, at[1] + y, z)) for ring, z in ((out, z0), (out, z1), (in_, z1), (in_, z0)) for x, y in ring]; F = [(k * n + i, k * n + (i + 1) % n, (k + 1) % 4 * n + (i + 1) % n, (k + 1) % 4 * n + i) for k in range(4) for i in range(n)]; uv = []
    for k, f in enumerate(F): uv.append([((V[v].x if abs(V[f[0]].y - at[1]) > half - .1 and k < n else V[v].y) / 150, V[v].z / 150) if k // n % 2 == 0 else (V[v].x / 150, V[v].y / 150) for v in f])
    o = shape('holed', V, F, mat, uv); sharp(o); return o
def flue(x, y, z0, z1, R=13.4, l=27., n=28, foot=True, lip=True): # pipes of burnt clay stood one in the collar of the next, none quite like another; the lowest reaches over the kiln's own
    pipes = max(2, round((z1 - z0) / l)); l = (z1 - z0) / pipes; clay, soot = once('fired', lambda: fired(FIRED)), once('inpipe', lambda: ph('brown_mud_03', (.16, .15, .15), .8))
    for k in range(pipes):
        a, last, first = z0 + k * l, lip and k == pipes - 1, foot and k == 0; dx, dy, S = rnd(-.4, .4), rnd(-.4, .4), rnd(0, 99); wide = R + rnd(-.3, .3)
        prof = [(wide + (3.6 if first else 2.3), -1.2), (wide + (4.2 if first else 2.9), .2), (wide + (4.0 if first else 2.8), 4.2), (wide + (2.6 if first else 1.6), 6.2), (wide + .6, 7.4), (wide + .15, 9.2), (wide, l * .5), (wide - .2, l - 1)] + ([(wide + .4, l - 5), (wide + 2.4, l - 3.4), (wide + 2.8, l - 1.2), (wide + 1.6, l), (wide - 1., l - .4), (wide - 1.8, l - 3)] if last else [])
        if last: prof.pop(7)
        D = [0.]; [D.append(D[-1] + math.hypot(b[0] - a_[0], b[1] - a_[1])) for a_, b in zip(prof, prof[1:])]; u0, v0 = rnd(0, 1), rnd(0, 1); V, F, uv = [], [], []
        for r_, h in prof:
            for i in range(n): t = 2 * pi * i / n; w = r_ * (1 + .022 * noise.noise(Vector((cos(t) * 1.2, sin(t) * 1.2, h / 14 + S)))); V.append(Vector((x + dx + cos(t) * w, y + dy + sin(t) * w, a + h + .35 * noise.noise(Vector((cos(t), sin(t), S))))))
        for q in range(len(prof) - 1):
            for i in range(n): j = (i + 1) % n; F.append((q * n + i, q * n + j, q * n + n + j, q * n + n + i)); uv.append([(u0 + p / n * 2, v0 + D[e] / 60) for p, e in ((i, q), (i + 1, q), (i + 1, q + 1), (i, q + 1))])
        o = shape('flue', V, F, clay, uv); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
    top = [Vector((x + cos(2 * pi * i / n) * (R - 1.7), y + sin(2 * pi * i / n) * (R - 1.7), z)) for z in (z0 - 1, z1 - 2.6) for i in range(n)]; shape('inpipe', top, [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], soot, [[(i / n * 1.5, 0), (i / n * 1.5, 3), ((i + 1) / n * 1.5, 3), ((i + 1) / n * 1.5, 0)] for i in range(n)])      # open from end to end, black with soot
    if foot: turned((x, y, z0 - 1), [(R - 1.7, .1), (R + 3.4, 0)], soot, n=n)

def room(): # what belongs to the walls: a shelf and a row of pegs. The rest is the player's
    z = 156; board((-HX + 22, -90, z), (-HX + 22, 34, z), 24, 3.4, (0, 0, 1), 'Fresh', .6, .2); [board((-HX + 10, y, z - 26), (-HX + 30, y, z - 3), 4.4, 4.4, (0, 1, 0), 'Beam', .4, 0) for y in (-76, 20)]
    board((HX - 12, 66, 164), (HX - 12, 114, 164), 11, 3, (1, 0, 0), 'Beam', .5, .1); [pipe([(HX - 12, y, 163), (HX - 24, y, 168)], 1.5, cut_(), 9, (.2, 40)) for y in (74, 90, 106)]

@piece('PlayerHousePanes')
def f():
    if not lake.PANE: pieces['PlayerHouse'](); parts.clear()
    [shape('pane', q, [(0, 1, 2, 3)], once('pane', window_glass), [[(0, 0), (1, 0), (1, 1), (0, 1)]]) for q in lake.PANE[:len(WINDOWS)]]

@piece('PlayerHouseDoor')
def f(): # boards on two straps, a brace, a wooden latch on both sides
    W, H = 95., 210.; [board((0, y, 3.4), (0, y, H), d - .3, 4.4, (1, 0, 0), 'Fresh', .5, .2) for y, d in widths(.6, W, 19)]
    for z in (34, 166): board((-3.6, 5, z), (-3.6, W - 5, z), 14, 3, (1, 0, 0), 'Beam', .6, 0); box((2.7, 34, z), (.8, 66, 5), bare()); [bolt((3, y, z), (1, 0, 0), .9) for y in (8, 26, 44, 62)]; rod((2.4, -.6, z - 6), (2.4, -.6, z + 6), 1.7, bare(), 10)
    board((-3.5, 10, 42), (-3.5, W - 10, 158), 12, 2.8, (1, 0, 0), 'Beam', .5, 0)
    for s in (-1, 1): x = s * 2.4 - (3 if s < 0 else 0); pipe(path((x, 82, 92), (x + s * 5, 82, 97), (x + s * 5, 82, 111), (x, 82, 116), n=4), 1.3, cut_(), 9, (.2, 40))
    board((-6.4, 62, 122), (-6.4, 99, 122), 5, 2.4, (1, 0, 0), 'Beam', .5, 0)

if __name__ == '__main__': run(('PlayerHousePanes', 'PlayerHouseDoor'))
