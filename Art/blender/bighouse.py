"""The player's big house: a hall and three rooms of hewn timber, a second floor, a porch, inner doors, and a cellar of field stone.
  blender -b -P Art/blender/bighouse.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
It is put together with the tools of homestead.py, the small house, which stays as it is for those who have built it. Centimetres, X forward (the porch), Y left, Z up; the
origin lies in the middle of the ground floor, on its boards. In Unreal Y is turned round.
The cellar is a model of its own with the same origin. One walks down to it: under the upper half of the stairs of the hall a second flight goes through the floor along the gable, turns on
a landing over the rock and comes down into the room. The walls of field stone round that way belong to the cellar and reach up to the boards of the hall; where they are, the game leaves the
ground out (Tools/ground_hole.py, UGenesisSession::HouseGround). A body of 34 by 176 has to get through everywhere with 20 to spare: Art/blender/walk.py walks both stairs.
POINTS holds the places the game needs; Art/genesis/found/models.json carries them."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import homestead as hs
from homestead import *
import found
pieces.clear()

HX, HY, TOP, RISE = 410., 540., 380., 370.
UP, DOWN = 290., -450.                                      # the boards of the second floor, the earth of the cellar
IN_X, IN_Y = HX - 9, HY - 9                                 # the inner faces of the timbers
hs.HX, hs.HY, hs.TOP, hs.RISE = HX, HY, TOP, RISE; hs.lake.PANE = PANE = []
hs.WINDOWS = WINDOWS = [(1, HX, (290., 394., 96., 192.)), (1, HX, (-290., -186., 96., 192.)), (1, -HX, (-250., -146., 96., 192.)), (1, -HX, (-470., -366., 96., 192.)), (0, HY, (-200., -96., 84., 180.)), (0, HY, (180., 284., 84., 180.)), (0, -HY, (-300., -196., 84., 180.))]
GABLE = (-62., 62., 396., 496.)                             # a window in each gable, for the second floor
DOORWAY = (-52., 52., -2., 216.); KILN = (-320., 361.); SECOND = (-320., 447.)      # the kiln's pipe, and that of the machine in the cellar
WALL1, WALL2, WALLB, WALLC, STAIR = 145., 40., -90., 60., (-531., -441.)      # hall | work and fun, the wall upstairs, bedroom | hall, work | fun, the strip along the gable where the stairs lie
UP0, UP1, WELL = 310., -50., 310.                           # the stairs: from X, to X; the opening over them ends at WELL: at 230 nobody came past the third step, the beam there is at the height of the forehead
SKIRT = STAIR[1] + 4                                        # the boards that close the stairs towards the hall
DIVE, LAND, TURN = -25., (260., 350., -261.), -239.          # the stairs to the cellar: where they leave the hall, the landing from X to X and its height, where they reach the earth
WAY = (-23., 284., -532., SKIRT)                             # the opening they need in the floor of the hall
BEAMS = (SKIRT + 8, -320., -205., -90., 30., WALL1, 232., 314., 494.) # where the beams lie under both floors
C_X, C_Y, C_TOP, BENEATH = (-470., 375.), 545., -150., -175.      # the cellar: its walls, the top of its ceiling, the lower side of its beams
CHESS = (-340., -80.)
LEAF = 84.                                                  # an opening for the inner door
roof_at = hs.roof_at; TIE = 606.; KNEE = (roof_at(0) - 8 - TIE) / (roof_at(0) - roof_at(100)) * 100      # the height of the tie beams upstairs, and how far from the middle the roof comes down to it
long = hs.lake.house.long; WOOD['Pale'], WOOD['Worn'], WOOD['Deck'], WOOD['Board'] = (long((0, 11), g, k) for g, k in (((1.56, 1.42, 1.30), .1), ((1.24, 1.13, 1.03), 0.), ((1.06, 1.00, .92), 0.), ((.98, .97, .98), 0.)))      # ceiling, floor, porch and steps, the rest
WOOD['Split'], WOOD['Shake'] = long((15, 19), (.80, .76, .72)), long((15, 18), (.68, .68, .70))      # shingles, a little moss on a few
WOOD['Hewn'] = (*WOOD['Hewn'][:4], (1.22, 1.08, .92), .36); WOOD['Fresh'] = (*WOOD['Fresh'][:4], (1.30, 1.17, 1.00), .36)      # less orange than the small house
def shade(o, k): # the same picture, darker by a factor: no new picture in memory
    if k < .92: o.data.materials[0] = found.dark(o.data.materials[0], round(k * 6) / 6)
    return o
def damp(m, k, wet): # the same picture, darker, and green where the wood never dries
    if not wet: return found.dark(m, k)
    n = f'{m.name}_Damp{wet}{round(k * 100)}'
    if n not in mats:
        c = found.dark(m, k).copy(); c.name = n; q = next(x for x in c.node_tree.nodes if x.bl_idname == 'ShaderNodeMix'); q.inputs[7].default_value = (k * (.97, .88)[wet - 1], k * (1.0, .93)[wet - 1], k * (.88, .74)[wet - 1], 1); mats[n] = c
    return mats[n]
def aged(m, k): # the same picture, greyer
    n = f'{m.name}_Aged{round(k * 100)}'
    if n not in mats: c = found.dark(m, k).copy(); c.name = n; q = next(x for x in c.node_tree.nodes if x.bl_idname == 'ShaderNodeMix'); q.inputs[7].default_value = (k * .92, k * .98, k * 1.06, 1); mats[n] = c
    return mats[n]
def bellied(a, b, w, t, face): # a timber of the walls: hewn on its beds, left round on its faces; wet and dark near the ground, bleached under the eaves
    a, b, up = Vector(a), Vector(b), Vector(face).normalized(); way = (b - a).normalized(); L = (b - a).length; side = up.cross(way).normalized(); up = way.cross(side); _, along, cuts_, tile, _, _ = WOOD['Hewn']
    i = random.randrange(len(cuts_) - 1); c0, c1 = cuts_[i] + .006, cuts_[i + 1] - .006; u0, s_ = random.random(), random.uniform(0, 99); n = max(2, round(L / 17)); flip = random.random() < .5
    ring = [(x * w / 2, -(t / 2 - 1.8 + 5.0 * (1 - abs(x) ** 2.3))) for x in (-1, -.86, -.6, -.3, 0, .3, .6, .86, 1)]; ring += [(-x, -y) for x, y in ring]; m = len(ring); q = [0.]; [q.append(q[-1] + math.hypot(ring[(j + 1) % m][0] - ring[j][0], ring[(j + 1) % m][1] - ring[j][1])) for j in range(m)]; half = q[-1] / 2; V, F, uv = [], [], []
    for k in range(n + 1):
        l = L * k / n; c = a + way * l + side * .7 * noise.noise(Vector((l / 130, s_, 0))) + up * 1.1 * noise.noise(Vector((l / 110, s_, 9)))
        for j, (x, y) in enumerate(ring): g = .75 * noise.noise(Vector((l / 23, s_ + j // 9 * 5.7, j % 9 * .22))) + .3 * noise.noise(Vector((l / 7, s_ + j * .5, 3))); V.append(c + side * x + up * (y + math.copysign(g, y)))
    def tex(l, v): v = v / half; v = v if v <= 1 else 2 - v; v = c0 + (c1 - c0) * (1 - v if flip else v); return (u0 + l / tile, 1 - v) if along else (v, u0 + l / tile)
    for k in range(n):
        for j in range(m): e = (j + 1) % m; F.append((k * m + j, k * m + e, k * m + m + e, k * m + m + j)); uv.append([tex(L * k / n, q[j]), tex(L * k / n, q[j + 1]), tex(L * (k + 1) / n, q[j + 1]), tex(L * (k + 1) / n, q[j])])
    for r0 in (0, n * m): f = tuple(range(r0, r0 + m)); F.append(f if r0 else f[::-1]); at = endmap(); p = [at(x / (w + 2), y / (w + 2)) for x, y in ring]; uv.append(p if r0 else p[::-1])
    o = shape('wall', V, F, wood('Hewn'), uv); o.data.materials.append(endgrain()); [setattr(f, 'material_index', 1) for f in o.data.polygons[-2:]]; o.data.polygons.foreach_set('use_smooth', [True] * (len(F) - 2) + [False] * 2); sharp(o, .6)
    z = (a.z + b.z) / 2; far = math.copysign(1, a.dot(up)); back = abs(up.x) > .5 and a.x < 0; wet = 2 if z < (30 if back else 5) else 1 if z < (54 if back else 30) else 0; k = min(1, (.54 if z < 5 else .64 if z < 30 else .78 if z < 54 else .90 if z < 300 else .99) * random.uniform(.92, 1.06))
    o.data.materials.append(damp(wood('Hewn'), round(k * 6) / 6, wet) if wet or k < .92 else wood('Hewn')); [setattr(f, 'material_index', 2) for f in o.data.polygons[:-2] if (f.center * 100 - a).dot(up) * far > 2]; return o      # rain and splashes reach only its outer face
hs.WALL = bellied
hs.clay_ = clay_ = lambda: once('bigdaub', lambda: ph('clay_plaster', (1.25, 1.21, 1.12), .74))      # the clay between logs and stones: a dull grey, a little darker than the walls inside
hs.STEP = 15.      # the porch lies 33 over the ground: two treads of 15, the lower one a hand's breadth of wood over the grass
TONES = ((.58, .545, .485), (.51, .48, .43), (.63, .59, .52))
def stony(): mats.update({f'stone{n}': ph('rock_pitted_mossy', g, .82) for n, g in enumerate(TONES)})      # the stones of the walls: one kind of rock, no two quite alike
POINTS = {}

def boards_(z, x0, x1, y0, y1, holes, t=5, kind='Fresh', worn=lambda x, y: 1., nails=True): # a floor: boards along Y, cut where there is an opening. holes: x0, x1, y0, y1
    for x, d in widths(x0, x1, 23):
        cut = sorted((a, b) for p, q, a, b in holes if x + d / 2 > p + 1 and x - d / 2 < q - 1); m = rnd(-200, 200); at, got = y0, []
        for a, b in cut: got.append((at, a)); at = max(at, b)
        for a, b in got + [(at, y1)]:
            for p, q in (((a, m - .2), (m + .2, b)) if a + 60 < m < b - 60 else ((a, b),)):
                if q - p > 4: shade(board((x, p, z - t / 2), (x, q, z - t / 2), d - .4, t, (0, 0, 1), kind, .5, .12), min(1, worn(x, (p + q) / 2) * random.uniform(.88, 1.04))); nails and [nail((x + e * d * .27, y, z - .1), (0, 0, 1), .55) for y in (p + 6, q - 6) for e in (-1, 1)]
def clip(o, lo, hi=9999.): # sawn off level
    for v in o.data.vertices: v.co.z = min(hi, max(lo, v.co.z * 100)) * .01
    return o
def descent(at, way, z0, z1, wide, L, n, under=0., foot=0.): # stairs down from the middle of an upper edge: treads that lie over their risers, between two strings that end just above them, so that no foot catches. under: from there on they are boarded below. foot: how far the strings go on
    way = Vector((*way, 0)); side = Vector((-way.y, way.x, 0)); P = lambda l, s, z: Vector((*at, 0)) + way * l + side * s + Vector((0, 0, z)); rise, run = (z0 - z1) / n, L / (n - 1); k = rise / run; c = math.sqrt(1 + k * k); up = (way * k + Vector((0, 0, 1))).normalized()
    line = lambda l: z0 - k * l + 3.6 - 13 * c # the middle of the strings
    for s in (-1, 1): clip(hewn(P(-14, s * (wide / 2 - 3.5), line(-14)), P(L + foot, s * (wide / 2 - 3.5), line(L + foot)), 26, 7, side, 'Fresh', wave=.2), z1 - (24 if not foot else 3), z0 - 5.2)
    for i in range(n - 1): z = z0 - rise * (i + 1); board(P(run * (i + .5) + .7, 5 - wide / 2, z - 2.3), P(run * (i + .5) + .7, wide / 2 - 5, z - 2.3), run + 4.6, 4.6, (0, 0, 1), 'Deck', .8, .15)
    for i in range(n): board(P(run * i + .4, 6 - wide / 2, z0 - rise * (i + .5) - 2.45), P(run * i + .4, wide / 2 - 6, z0 - rise * (i + .5) - 2.45), rise - 4.5, 2., way, 'Deck', .3, 0)      # the grain runs across, as in the treads
    if under: [board(P(under, s, line(under) - 11.5 * c), P(L, s, line(L) - 11.5 * c), d - .3, 2.2, up, 'Fresh', .4, .1) for s, d in widths(6 - wide / 2, wide / 2 - 6, 21)]
def flight(x0, z0, x1, z1, y0, y1, n): # stairs along X: two strings, treads let into them, risers, so that nobody looks through from below
    s = 1 if x1 > x0 else -1; run, rise = abs(x1 - x0) / n, (z1 - z0) / n; w = y1 - y0
    for y in (y0 + 4.5, y1 - 4.5): clip(hewn((x0 - s * 4, y, z0 - 9), (x1 + s * 2, y, z1 - 13), 27, 7, (0, 1, 0), 'Fresh', wave=.25), min(z0, z1) - .2)      # their feet stand on the boards, one walks under them
    for i in range(n):
        x, z = x0 + s * run * (i + .5), z0 + rise * (i + 1 if rise > 0 else i); z = z if rise > 0 else z0 + rise * (i + 1)
        if i < n - 1 or rise < 0: board((x - s * 1.6 * (1 if rise > 0 else -1), y0 + 6, z - 2.3), (x - s * 1.6 * (1 if rise > 0 else -1), y1 - 6, z - 2.3), run + 4.4, 4.6, (0, 0, 1), 'Deck', .8, .15)
        e = x0 + s * run * (i if rise > 0 else i + 1); board((e + s * (1.2 if rise > 0 else -1.2), (y0 + y1) / 2, z - (4.7 if i < n - 1 or rise < 0 else 5.2) if rise > 0 else z - 4.7), (e + s * (1.2 if rise > 0 else -1.2), (y0 + y1) / 2, z - abs(rise) - .2), w - 13, 2., (1, 0, 0), 'Fresh', .3, 0) if rise > 0 or i < n - 1 else None
def rail(q, h=94., gap=88., bars=2): # posts, a hand rail and two bars under it
    q = [Vector(p) for p in q]; foot = [q[0]]
    for a, b in zip(q, q[1:]): n = max(1, round((b - a).length / gap)); foot += [a.lerp(b, (i + 1) / n) for i in range(n)]
    for p in foot: hewn(p - Vector((0, 0, 3)), p + Vector((0, 0, h - 3)), 8, 8, (1, 0, 0), wave=.25)
    for a, b in zip(q, q[1:]):
        w = (b - a).normalized(); side = Vector((-w.y, w.x, 0)).normalized(); hewn(a - w * 6 + Vector((0, 0, h)), b + w * 6 + Vector((0, 0, h)), 9, 7, side, wave=.3)
        for k in range(bars): z = h * (k + 1) / (bars + 1); pipe([a + Vector((0, 0, z)), (a + b) / 2 + Vector((0, 0, z + rnd(-1, 1))), b + Vector((0, 0, z))], 2.5, peel(random.randrange(4)), 9, (.4, 120), lumps=.06)
def partition(along, at, lo, hi, z0, top, holes, w=21, kinds=('Fresh', 'Fresh')): # upright boards on both sides of a frame. top: a number or the roof at that place
    top_ = top if callable(top) else lambda u: top; put_ = lambda u, d, z: (at + d, u, z) if along else (u, at + d, z); face = (1, 0, 0) if along else (0, 1, 0)
    for s in (-1, 1):
        for u, d in widths(lo, hi, w):
            cut = [(p, q, t) for p, q, t in holes if u + d / 2 > p + 1 and u - d / 2 < q - 1]; t = max(top_(u - d / 2), top_(u + d / 2)); a, b = u - d / 2, u + d / 2; k0 = len(parts)
            if cut:
                p, q, t0 = cut[0]
                if t > t0 + 3: board(put_(u, s * (4.6 + rnd(0, .4)), t0), put_(u, s * 4.8, t), d - .3, 2.8, face, kinds[s > 0], .35, .12)
                for m0, m1 in ((a, min(b, p)), (max(a, q), b)): m1 - m0 > 2 and board(put_((m0 + m1) / 2, s * 4.8, z0), put_((m0 + m1) / 2, s * 4.8, t0), m1 - m0 - .3, 2.8, face, kinds[s > 0], .35, 0)
            elif t > z0 + 5: board(put_(u, s * (4.6 + rnd(0, .4)), z0), put_(u, s * 4.8, t), d - .3, 2.8, face, kinds[s > 0], .35, .12)
            if callable(top): [setattr(v.co, 'z', min(v.co.z, top_(v.co[1 if along else 0] * 100) * .01)) for o in parts[k0:] for v in o.data.vertices]      # cut along the slope
    for u in [lo + 5, hi - 5] + [e for p, q, t in holes for e in (p - 4, q + 4)]: hewn(put_(u, 0, z0), put_(u, 0, min(top_(u - 4), top_(u + 4)) - 1), 8, 6.3, (0, 1, 0) if along else (1, 0, 0), wave=.1)
    for p, q, t in holes: # the frame round a doorway stands out on both sides
        for u in (p + 1.2, q - 1.2): board(put_(u, 0, z0), put_(u, 0, t + 1), 17, 3.6, (0, 1, 0) if along else (1, 0, 0), 'Beam', .6, .1)
        board(put_(p - 1.4, 0, t - .8), put_(q + 1.4, 0, t - .8), 17.8, 4, (0, 0, 1), 'Beam', .6, .1); board(put_(p, 0, z0 + .5), put_(q, 0, z0 + .5), 15, 2.6, (0, 0, 1), 'Beam', .7, 0)
def daubed(along, at, lo, hi, z0, top, holes): # a wall between rooms: timbers with clay between them, limed white long ago; its faces lie where those of partition() lie. top: a number or the height at that place
    top_ = top if callable(top) else lambda u: top; put_ = lambda u, d, z: (at + d, u, z) if along else (u, at + d, z); face = (1, 0, 0) if along else (0, 1, 0); m = once('limed', lambda: ph('clay_plaster', (1.90, 1.86, 1.75), .74))
    cuts = [lo] + [v for h in sorted(holes) for v in h[:2]] + [hi]; full = list(zip(cuts[::2], cuts[1::2]))
    for a, b, z in [(a, b, z0) for a, b in full] + [(p, q, t) for p, q, t in holes]:
        for s in (-1, 1): # the plaster is a hand's work: a net of points, a little uneven, that shrinks back from the timbers
            nu, nv = max(1, round((b - a) / 14)), max(1, round((max(top_(a), top_(b)) - z) / 14)); V = [put_(a + (b - a) * i / nu, s * (4.9 + (rnd(-.35, .35) if 0 < i < nu and 0 < j < nv else 0)), z + (top_(a + (b - a) * i / nu) - z) * j / nv) for i in range(nu + 1) for j in range(nv + 1)]
            F = [(i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]; F = F if (s > 0) == bool(along) else [f[::-1] for f in F]
            o = shape('daub', V, F, m, [[(V[k][1 if along else 0] * .0062 + s * .31, V[k][2] * .0062) for k in f] for f in F]); [setattr(p, 'use_smooth', True) for p in o.data.polygons]
    tall = (0, 1, 0) if along else (1, 0, 0); T = lambda a, b, wide, wave=.35: hewn(a, b, wide, 12.4, face, wave=wave)       # timbers show on both sides
    for a, b in full:
        n = max(1, round((b - a) / 116)); L = (b - a - 11) / n
        for i in range(n + 1): u = a + 5.5 + L * i; T(put_(u, 0, z0), put_(u, 0, top_(u) - 1), 11)
        T(put_(a, 0, z0 + 6), put_(b, 0, z0 + 6), 12)
        for i in range(n):
            u = a + 5.5 + L * i; T(put_(u, 0, z0 + 92), put_(u + L, 0, z0 + 92), 8.5, .25)
            if L > 60 and not callable(top) and (i == 0 or i == n - 1): p, q = (u + 5, u + L * .62) if i == 0 else (u + L - 5, u + L * .38); T(put_(p, 0, z0 + 176), put_(q, 0, top - 12), 8.5, .25)       # short braces under the rail, only at the ends of a wall
    line = [(u, top_(u)) for u in ([lo] + [u for u in (-KNEE, KNEE) if callable(top)] + [hi])]; [T(put_(u, 0, m - 6), put_(v, 0, n_ - 6), 13) for (u, m), (v, n_) in zip(line, line[1:])]
    for p, q, t in holes: # the frame round a doorway, as in partition()
        for u in (p + 1.2, q - 1.2): board(put_(u, 0, z0), put_(u, 0, t + 1), 17, 3.6, tall, 'Beam', .6, .1)
        T(put_(p, 0, t + 5), put_(q, 0, t + 5), 9); board(put_(p - 1.4, 0, t - .8), put_(q + 1.4, 0, t - .8), 17.8, 4, (0, 0, 1), 'Beam', .6, .1); board(put_(p, 0, z0 + .5), put_(q, 0, z0 + .5), 15, 2.6, (0, 0, 1), 'Beam', .7, 0)
def masonry(a, b, out, z0, z1, r, size=(38, 62), h_=(21, 30)): # field stones in clay; out: the way the wall looks
    a, b, out = Vector((*a, 0)), Vector((*b, 0)), Vector((*out, 0)); L = (b - a).length; w = (b - a).normalized(); z = z0
    while z < z1 - 6:
        h = min(z1 - z, r.uniform(*h_)); h = z1 - z if z1 - z - h < 14 else h; u = -r.uniform(0, 16)
        while u < L: l = r.uniform(*size); l = min(l, L - u + 8); l > 9 and fieldstone(a + w * (u + l / 2) + out * r.uniform(-1.5, 2.5) + Vector((0, 0, z + h / 2)), w, out, l * .56, 12, h * .59, r); u += l
        z += h
def grid(name, at, nu, nv, mat, tile): # a skin over a net of points; at(i, j) in cm
    P = [[Vector(at(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]; V = [p for q in P for p in q]; F = [(i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]
    du = [0.]; [du.append(du[-1] + (P[i + 1][nv // 2] - P[i][nv // 2]).length) for i in range(nu)]; dv = [0.]; [dv.append(dv[-1] + (P[nu // 2][j + 1] - P[nu // 2][j]).length) for j in range(nv)]
    o = shape(name, V, F, mat, [[(du[v // (nv + 1)] / tile, dv[v % (nv + 1)] / tile) for v in f] for f in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); return o

@piece('BigHouseCellar')
def f():
    stony(); r = random.Random(12); (X0, X1), Y = C_X, C_Y; X = X1; mid, wide = (X0 + X1) / 2, X1 - X0; mortar = clay_(); top = C_TOP - 4
    masonry((X1, -Y), (X0, -Y), (0, 1), DOWN - 6, top, r); masonry((X0, -Y), (X0, Y), (1, 0), DOWN - 6, top, r); masonry((X0, Y), (X1, Y), (0, -1), DOWN - 6, top, r); zc, h = (DOWN - 20 + C_TOP) / 2, C_TOP - DOWN + 20
    for at, size in (((mid, -Y - 5, zc), (wide + 80, 8, h)), ((mid, Y + 5, zc), (wide + 80, 8, h)), ((X0 - 5, 0, zc), (8, 2 * Y, h)), ((X1 + 34, 0, zc), (8, 2 * Y + 20, h))): box(at, size, mortar)
    # the way down goes through its ceiling: along the gable from S on, over the landing and over the second flight as far as a head reaches
    L0, L1, low = LAND; S, W, E, N, H = 105., L0 - 3, L1 + 7, -255., -431.      # where the opening begins; its sides: west, east, north; the side towards the hall
    for x0, x1, y0 in ((X0 - 28, S, -Y - 10), (S, W, H), (W, E, N), (E, X1 + 56, -Y - 10)):
        box(((x0 + x1) / 2, (y0 + Y + 10) / 2, C_TOP - .5), (x1 - x0, Y + 10 - y0, 1), mortar); boards_(C_TOP - .5, max(x0, X0 - 4), min(x1, X1 + 30), max(y0, -Y - 4), Y + 4, [], nails=False)
    for a, b, out, back in (((DIVE - 12, H + 12), (W - 12, H + 12), (0, -1), ((W + DIVE) / 2 - 12, H + 20, W - DIVE + 18, 8)), ((W - 21, H + 18), (W - 21, N + 16), (1, 0), (W - 29, (H + N) / 2 + 14, 8, N - H + 12)), ((W - 21, N + 21), (E + 21, N + 21), (0, -1), ((W + E) / 2, N + 29, E - W + 58, 8)), ((E + 21, N + 16), (E + 21, -Y - 3), (-1, 0), (E + 29, (N - Y) / 2 + 4, 8, N + Y + 30)), ((DIVE - 12, -Y), (E + 23, -Y), (0, 1), ((E + DIVE) / 2, -Y - 8, E - DIVE + 40, 8))):
        masonry(a, b, out, -157 if out[0] >= 0 else -172, -9, r); box((*back[:2], -84), (*back[2:], 160), mortar)      # its walls stand on the beams and the rock, clay behind them
    def rock(u, v): # the bare rock: blocks between joints that dip to one side, no two alike
        y, z = -Y - 14 + (2 * Y + 28) * u, DOWN - 14 + (C_TOP + 8 - DOWN) * v; q = Vector((0, y, z)); w = Vector((3.1, (y + .32 * z) / 92 + .30 * noise.noise(q / 60), (z - .24 * y) / 50 + .30 * noise.noise(q / 60 + Vector((9, 0, 0))))); d_, near = noise.voronoi(w); W = [math.exp(-(d - d_[0]) * 26) for d in d_]; T = sum(W)
        out = sum(k * (15 * noise.cell(c * 7.3) + noise.noise(c * 3.7) * (w.y - c.y) * 11 + noise.noise(c * 5.1) * (w.z - c.z) * 11) for k, c in zip(W, near)) / T; joint = max(0, 1 - (d_[1] - d_[0]) / .09) ** 2 # each block its own depth and lean, a soft step to the next and a crack between
        x = (X + 5 - out + 6.5 * joint * (.4 + .8 * abs(noise.noise(q / 45))) - 11 * noise.noise(q / 130) - 3.4 * noise.noise(q / 24) - 1.7 * noise.noise(q / 9) - .7 * noise.noise(q / 3.6)); by = min(1, max(0, (-60 - y) / 80)); return (x + (361.5 + 8 * math.tanh((x - 361.5) / 12) - x) * by * by * (3 - 2 * by), y, z)      # beside the stairs it was hewn back
    o = grid('rock', rock, 460, 136, once('cellarrock', lambda: ph('rock_face_03', (.78, .76, .74), .45)), 190); sharp(o, 1.1)
    grid('earth', lambda u, v: (X0 - 12 + (wide + 48) * u, -Y - 12 + (2 * Y + 24) * v, DOWN + 1.6 * noise.noise(Vector((u * 10, v * 13, 2))) + .5 * noise.noise(Vector((u * 50, v * 68, 5)))), 80, 110, once('trodden', lambda: ph('brown_mud_03', (.62, .56, .50), .25)), 170)
    g = random.Random(9) # rubble at the foot of the rock, flat stones where one walks
    for _ in range(54): y = g.uniform(-Y + 20, Y - 20); s = g.uniform(3.5, 13); y < -80 or fieldstone(Vector((X - 4 - g.random() ** 2 * 34, y, DOWN + s * .35)), Vector((cos(y), sin(y), 0)), Vector((-sin(y), cos(y), 0)), s, s * .8, s * .6, g)
    P = path((305, -138, 0), (262, -14, 0), (110, 52, 0), (-60, 110, 0), (-120, 330, 0), (-200, 415, 0), n=60); P = [P[i] for i in range(0, len(P), 14)]
    for p in P: a = g.uniform(27, 35); fieldstone(p + Vector((g.uniform(-9, 9), g.uniform(-9, 9), DOWN + .6)), Vector((cos(a), sin(a), 0)), Vector((-sin(a), cos(a), 0)), a * .72, a * .55, 4.6, g)
    # its ceiling: planks on beams, a long beam on two posts under them; over the generator's cable corner no beam
    for y, x in ((H + 7, W - 5), (-300, W - 13), *[(y, X1 + 26) for y in (CHESS[1], 60, 200, 316, 520)]): hewn((X0 - 8, y, BENEATH + 10), (x, y, BENEATH + 10), 20, 19, (0, 1, 0))
    hewn((W - 13, H - 5, BENEATH + 10), (W - 13, N + 20, BENEATH + 10), 20, 19, (1, 0, 0)); hewn((W - 23, N + 10, BENEATH + 10), (X1 + 26, N + 10, BENEATH + 10), 20, 19, (0, 1, 0)); hewn((S - 7, -Y, BENEATH + 10), (S - 7, H, BENEATH + 10), 20, 10, (1, 0, 0)); hewn((E + 8, -Y - 2, C_TOP - 1), (E + 8, N + 23, C_TOP - 1), 9, 25, (1, 0, 0), wave=.25)      # the frame of the opening
    for y in (H + 7, N + 10): fieldstone(Vector((W - 13, y, DOWN + 3)), Vector((1, 0, 0)), Vector((0, 1, 0)), 19, 18, 8, g); hewn((W - 13, y, DOWN + 7), (W - 13, y, BENEATH + 2), 17, 17, (1, 0, 0))
    hewn((-50, H + 7, BENEATH - 11), (-50, Y + 8, BENEATH - 11), 23, 21, (0, 0, 1))
    for y in (-200, 130): fieldstone(Vector((-50, y, DOWN + 4)), Vector((1, 0, 0)), Vector((0, 1, 0)), 24, 23, 10, g); hewn((-50, y, DOWN + 9), (-50, y, BENEATH - 22), 19, 19, (1, 0, 0)); [hewn((-50, y + s * 7, BENEATH - 82), (-50, y + s * 56, BENEATH - 25), 10, 10, (1, 0, 0), wave=.3) for s in (-1, 1)]
    hewn((-50, H + 7, DOWN), (-50, H + 7, BENEATH - 22), 17, 17, (1, 0, 0)); turned((*CHESS, BENEATH - 6), [(1.6, 0), (2.2, .8), (1.7, 7)], cut_(), n=12)
    # the stairs: down along the gable from the hall, a landing on two posts, and on into the room
    top = STAIR[1]; descent((DIVE, (-532 + H - 1) / 2), (1, 0), 0., low, H + 531, L0 - DIVE, 14, under=S - DIVE - 4)
    for y, d in widths(-Y + 8, top + 3, 22): board((L0 - 3, y, low - 2.5), (L1 + 20, y, low - 2.5), d - .4, 5, (0, 0, 1), 'Deck', .7, .12)
    for x in (L0 + 8, L1 - 8): hewn((x, -Y, low - 13), (x, top - 1, low - 13), 16, 12, (1, 0, 0)); hewn((x, top - 12, DOWN), (x, top - 12, low - 21), 13, 13, (1, 0, 0)); hewn((x, top - 18, low - 66), (x, top - 62, low - 22), 9, 9, (1, 0, 0), wave=.3)
    hewn((L0 - 4, top - 12, low - 13), (L1 + 18, top - 12, low - 13), 15, 11, (0, 1, 0)); descent(((L0 + L1) / 2, top), (0, 1), low, DOWN, L1 - L0, TURN - top, 10, foot=16.)
    k = (low - DOWN) / 10 / ((TURN - top) / 9); at = lambda y, h: Vector((L0 - 4, y, low - k * (y - top) + h)); hewn((L0 - 4, TURN + 5, DOWN - 3), (L0 - 4, TURN + 5, DOWN + 104), 10, 10, (1, 0, 0), wave=.2); hewn(at(top + 16, 84), at(TURN + 9, 84), 8, 6, (1, 0, 0), wave=.3)      # a rail from the landing to the post at their foot
    for y in (top + 20, top + 62, top + 104, top + 146, top + 188): hewn(at(y, -14), at(y, 82), 6, 6, (1, 0, 0), wave=.2)
    y = N + 10 + 8.9; box((L0 - 16, y, low - 8), (15, .9, 112), once('plate', lambda: ph('rusty_metal_04', (.42, .40, .38), .8))); box((L0 - 16, y + .1, low + 24), (15.1, .9, 50), once('plate_black', lambda: ph('rusty_metal_04', (.13, .12, .115), .9))); [bolt((L0 - 16 + s * 6, y + .6, low - 8 + t * 52), (0, 1, 0), .8) for s in (-1, 1) for t in (-1, 1)]      # iron behind the torch on the post, black where the flame stands
    x, y = SECOND; flue(x, y, DOWN + 235, C_TOP - 2, R=14.6); turned((x, y, C_TOP - 9), [(16, 0), (21.5, .4), (22.5, 1.6), (21.5, 3.2)], mortar, n=28) # slips over the generator's own chimney

def tilted(at, size, way, up, mat): # a box that lies on a slope
    o = box((0, 0, 0), size, mat); o.data.transform(Matrix.Translation(Vector(at) * .01) @ Matrix((way, up.cross(way), up)).transposed().to_4x4()); return o
def chimney(r): # both pipes go through a slab in the ceiling; above it a stack of field stones, on through the roof, a pot for each
    (cx, y1), (_, y2) = KILN, SECOND; cy, hx, hy = (y1 + y2) / 2, 34., 77.; slate = once('slab', lambda: ph('castle_wall_slates', (.80, .76, .70), .3)); base = UP - 27
    for y in (y1, y2): holed((cx, y), 43, 16.5, base, base + 8, slate); turned((cx, y, base - 2.4), [(16.2, 0), (20.5, .4), (21.5, 1.6), (20.5, 3.2)], clay_(), n=28)
    z, q, top = base + 8, 0, 800.
    kept = {n: mats.get(n) for n in ('stone0', 'stone1', 'stone2')}; warm = [ph('rock_pitted_mossy', g, .8) for g in ((.62, .545, .455), (.46, .415, .36), (.72, .63, .52))]      # warm grey, black with soot below the pots
    while z < top:
        h = r.uniform(15, 21); left = top - z; mats.update({f'stone{n}': m if left > 62 else found.dark(m, .67 if left > 40 else .5 if left > 20 else .33) for n, m in enumerate(warm)})
        for w_, o_, half, off in ((Vector((0, 1, 0)), Vector((1, 0, 0)), hy, hx), (Vector((0, -1, 0)), Vector((-1, 0, 0)), hy, hx), (Vector((-1, 0, 0)), Vector((0, 1, 0)), hx, hy), (Vector((1, 0, 0)), Vector((0, -1, 0)), hx, hy)):
            e = half + (-6 if (q % 2) == (half == hx) else 6); n = max(2, round(2 * e / 40)); c = [-e] + [-e + 2 * e * (i + r.uniform(-.34, .34)) / n for i in range(1, n)] + [e]
            for a, b in zip(c, c[1:]): turn = r.uniform(-.16, .16); fieldstone(Vector((cx, cy, z + h / 2 + r.uniform(-1.5, 1.5))) + o_ * (off - 5 + r.uniform(-1.5, 1)) + w_ * (a + b) / 2, w_ * cos(turn) + Vector((0, 0, sin(turn))), o_, (b - a) * .54 * r.uniform(.86, 1.06), 12, h * .57 * r.uniform(.85, 1.1), r)
            if r.random() < .55 and z + 2 * h < top: u = r.uniform(-.55, .55) * half; turn = r.uniform(-.5, .5); fieldstone(Vector((cx, cy, z + h)) + o_ * (off - 4) + w_ * u, w_ * cos(turn) + Vector((0, 0, sin(turn))), o_, r.uniform(13, 21), 12.5, r.uniform(14, 18), r)      # here and there one that is as high as two
        if q % 2 == 0 and z + 2 * h < top + 4: # the corners: big ones, laid by turns along either side
            for sx in (-1, 1):
                for sy in (-1, 1): lies = (q // 2 + (sx * sy > 0)) % 2; w_, o_ = (Vector((1, 0, 0)), Vector((0, sy, 0))) if lies else (Vector((0, 1, 0)), Vector((sx, 0, 0))); l, d = r.uniform(19, 24), 14; fieldstone(Vector((cx + sx * (hx + 8 - (l if lies else d)), cy + sy * (hy + 8 - (d if lies else l)), z + h)), w_, o_, l, d, h * r.uniform(.88, 1.02), r)
        z += h; q += 1
    for n, m in kept.items(): mats.pop(n, None) if m is None else mats.update({n: m})
    POINTS['smoke'] = None; box((cx, cy, (base + 8 + z) / 2), (2 * hx + 3, 2 * hy + 3, z - base - 11), clay_())
    n = 40; A = [2 * pi * i / n for i in range(n)]; ring = lambda k, h: [Vector((cx + max(-1, min(1, cos(a) * 1.35)) * hx * k, cy + max(-1, min(1, sin(a) * 1.35)) * hy * k, z + h + .5 * noise.noise(Vector((cos(a) * 3, sin(a) * 3, h))))) for a in A]; V = ring(1.04, -7) + ring(1., 0) + ring(.80, 4) + ring(.4, 5.4) + [Vector((cx, cy, z + 5.6))]
    F = [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for k in range(3) for i in range(n)] + [(3 * n + i, 3 * n + (i + 1) % n, 4 * n) for i in range(n)]; o = shape('crown', V, F, clay_(), [[((V[v].x + V[v].z) / 150, V[v].y / 150) for v in f] for f in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
    for y, more in ((y1, 27), (y2, 21)): flue(cx, y, z - 26, z + more, foot=False); turned((cx, y, z - 25), [(12, 0), (12, 1)], once('inpipe', None), n=20)
    # where it leaves the roof: slates let into the stones step by step up both sides, an apron below, a small ridge above that parts the water, clay in the joint
    k = RISE / HX; way = Vector((1, 0, k)).normalized(); up_ = Vector((-k, 0, 1)).normalized(); on = lambda x, y, h: Vector((x, y, roof_at(abs(x)))) + up_ * h; lead = once('flashing', lambda: ph('concrete_floor_02', (.47, .43, .38), .75))
    def sheet(at, l, w, seed, droop=2.2): # beaten by hand to the roof: at: the middle of its upper edge; it runs down from there, its lower edge turned onto the shingles
        nx, ny = max(4, round(l / 3)), max(4, round(w / 4)); y_ = up_.cross(way); P = lambda i, j, d: Vector(at) - way * (l * i / nx + .9 * noise.noise(Vector((j * .5, seed, 1))) * (i == nx)) + y_ * (w * (j / ny - .5)) + up_ * (.75 * noise.noise(Vector((i * .55, j * .4, seed))) - droop * max(0, i / nx - .75) * 4 * .6 - 1.4 * max(0, abs(j / ny - .5) - .42) * 12 + d)
        V = [P(i, j, d) for d in (0, -.7) for i in range(nx + 1) for j in range(ny + 1)]; K = (nx + 1) * (ny + 1); c = lambda i, j: i * (ny + 1) + j; F = [(c(i, j), c(i + 1, j), c(i + 1, j + 1), c(i, j + 1)) for i in range(nx) for j in range(ny)]
        rim = [c(0, j) for j in range(ny)] + [c(i, ny) for i in range(nx)] + [c(nx, j) for j in range(ny, 0, -1)] + [c(i, 0) for i in range(nx, 0, -1)]
        if (V[F[0][1]] - V[F[0][0]]).cross(V[F[0][2]] - V[F[0][0]]).dot(up_) < 0: F = [f[::-1] for f in F]
        F += [tuple(v + K for v in f[::-1]) for f in F]; F += [(a, b, b + K, a + K) for a, b in zip(rim, rim[1:] + rim[:1])]
        o = shape('sheet', V, F, lead, [[(V[v].x / 90, V[v].y / 90) for v in f] for f in F]); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); sharp(o, .7)
    for s in (-1, 1): # both sides: a leaf of lead at every course, and over its outer half the shingle that covers it
        for i in range(6):
            x = cx - hx + 14 + i * 13; sheet(on(x, cy + s * (hy + 8), 8.4 + rnd(-.3, .3)), 22, 18, i + s * 9.); soften(box((x - 7, cy + s * (hy + 1.6), roof_at(abs(x - 7)) + 20 + rnd(-1.5, 1.5)), (15, 2., 19), lead, (rnd(-.03, .03), rnd(-.09, .09), 0)), .5)
            y0, w = cy + s * (hy + 19.5 + rnd(-1.5, 1.5)), 16 + rnd(-1, 2); board(on(x - 26, y0, 9.4), on(x - 2, y0, 7.4), w, 1.8, up_, 'Shake', .35, .3)
        e, f_, g = on(cx + hx + 5, cy, 25), on(cx + hx + 3, cy + s * (hy + 14), 9), on(cx + hx + 46, cy, 9.5); solid([e, f_, g], [(0, 1, 2) if (f_ - e).cross(g - e).z > 0 else (2, 1, 0)], lead, 150)
    for j, y in enumerate((-1, 0, 1)): sheet(on(cx - hx + 1, cy + y * (hy * .72), 8.9 + .5 * (j % 2)), 24, hy * .72 + 14, 40. + j)      # the apron: three leaves, lapped
    soften(box((cx - hx - 2.2, cy, roof_at(abs(cx - hx)) + 17), (2.2, 2 * hy + 4, 17), lead), .5)
    c1, c2 = hx + 3, hy + 3; P = [Vector((cx + a * c1, cy + b * c2, roof_at(abs(cx + a * c1)) + 11)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]; Q = [u.lerp(v, i / 9) for u, v in zip(P, P[1:]) for i in range(9)] + [P[-1]]; pipe(Q, 3.4, clay_(), 10, (.3, 120), lumps=.2)
    flue(cx, y1, 148, base + 4); flue(cx, y2, 1, base + 4, l=26., foot=False); turned((cx, y2, 4.4), [(22, 0), (21.6, 1.8), (18.4, 3.6), (15.5, 4)], clay_(), n=28)
    POINTS['smoke'] = [(cx, y1, round(z + 27)), (cx, y2, round(z + 21))]
    u, x0, x1 = -IN_X + 2, 0, KILN[0] + 110 # flat stones for the kiln to stand on, as far as sparks fly
    while u < x1 - 8:
        d = min(x1 - u, rnd(38, 52)); v = y1 - 92
        while v < IN_Y - 10: l = min(IN_Y - 2 - v, rnd(40, 66)); l = IN_Y - 2 - v if IN_Y - 2 - v - l < 18 else l; soften(box((u + d / 2, v + l / 2, 1.4), (d - 1.4, l - 1.4, 7.), once('hearth', lambda: ph('castle_wall_slates', (.74, .71, .66), .3))), 1.1); v += l
        u += d

def gable(g): # boards over the timbers, a window in them, a lining within
    y = g * HY; C = widths(-HX - 6, HX + 6, 21); p, q, f, t = GABLE
    for side, off, kind in ((1, 6.3, 'Fresh'), (-1, 4.4, 'Fresh')):
        for x, d in C:
            top = max(roof_at(min(HX, abs(x - d / 2))), roof_at(min(HX, abs(x + d / 2)))); a, b = x - d / 2, x + d / 2
            if top < TOP + 12 or (side < 0 and abs(x) > HX - 14): continue
            spans = [(TOP - 2, top + 2, a, b)]
            if b > p + 1 and a < q - 1: spans = [(TOP - 2, f, a, b), (t, top + 2, a, b)] + [(f, t, m0, m1) for m0, m1 in ((a, min(b, p)), (max(a, q), b)) if m1 - m0 > 2]
            for z0, z1, m0, m1 in spans:
                o = board(((m0 + m1) / 2, y + g * side * off, z0), ((m0 + m1) / 2, y + g * side * off, z1), m1 - m0 - .3, 3.2, (0, 1, 0), kind, .4, .12); [setattr(v.co, 'z', min(v.co.z, (roof_at(min(HX, abs(v.co.x * 100))) - .3) * .01)) for v in o.data.vertices]
    for x, d in C[:-1]:
        e = x + d / 2
        if roof_at(abs(e)) > TOP + 26 and not p - 6 < e < q + 6: board((e, y + g * 8.8, TOP - 2), (e, y + g * 8.8, roof_at(abs(e)) - 2), 5, 2, (0, 1, 0), 'Beam', .35, .05)
        elif p - 6 < e < q + 6: board((e, y + g * 8.8, t + 9), (e, y + g * 8.8, roof_at(abs(e)) - 2), 5, 2, (0, 1, 0), 'Beam', .35, .05); board((e, y + g * 8.8, TOP - 2), (e, y + g * 8.8, f - 9), 5, 2, (0, 1, 0), 'Beam', .35, .05) if f - 9 > TOP + 6 else None
    board((0, y + g * 1.2, t + 5), (0, y + g * 1.2, roof_at(56) - 4), 112, 2, (0, 1, 0), 'Beam', .3, 0)      # between the two skins: no daylight through a seam over the window
    hewn((-HX - 2, y + g * 9, TOP + 1), (HX + 2, y + g * 9, TOP + 1), 13, 5, (0, 1, 0), wave=.2); window(0, y, GABLE)

def woodshed(): # against the back wall: split wood under a small roof of its own
    x0, x1, y0, y1 = -HX - 14, -HX - 104, 150, 470; m = (y0 + y1) / 2
    for y in (y0 + 6, m, y1 - 6):
        fieldstone(Vector((x1 + 8, y, -50)), Vector((1, 0, 0)), Vector((0, 1, 0)), 17, 16, 12, random.Random(int(y))); hewn((x1 + 8, y, -42), (x1 + 8, y, 158), 12, 12, (1, 0, 0)); hewn((x0 + 6, y, 206), (x1 - 12, y, 158), 11, 10, (0, 1, 0), wave=.3); hewn((x1 + 10, y, 116), (x1 + 44, y, 172), 8, 7, (0, 1, 0), wave=.2)
    hewn((x1 + 8, y0 - 14, 164), (x1 + 8, y1 + 14, 164), 12, 12, (1, 0, 0)); a, b = Vector((x1 - 16, 0, 166)), Vector((x0 + 4, 0, 214)); way = (b - a).normalized(); up_ = Vector((-way.z, 0, way.x)); up_ = up_ if up_.z > 0 else -up_; L = (b - a).length
    for u, d in widths(0, L, 22): board(a + way * u + Vector((0, y0 - 22, 0)) + up_ * 2, a + way * u + Vector((0, y1 + 22, 0)) + up_ * 2, d - .5, 2.6, up_, 'Fresh', .3, .15)
    for q in range(6):
        y = y0 - 24
        while y < y1 + 22:
            w = rnd(11, 20); e, t = max(-6, -6 + q * L / 5.6 + rnd(-1.4, .7)), min(L, -6 + q * L / 5.6 + 28)
            if t - e > 6: board(a + way * e + Vector((0, y + w / 2, 0)) + up_ * 6.4, a + way * t + Vector((0, y + w / 2, 0)) + up_ * 4.4, w - .4, 1.7, up_, 'Split', .3, .4)
            y += w
    for y in (y0 + 20, y1 - 20, m - 12, m + 12): [hewn((x, y, -44), (x, y, 118), 7, 7, (1, 0, 0), wave=.2) for x in (x0 - 24, x0 - 62)]
    for c0, c1, top in ((y0 + 26, m - 18, 13), (m + 18, y1 - 26, 9)):
        for row in range(top): [hs.firewood(Vector((x0 - 43 + rnd(-3, 3), c0 + 6 - (row % 2) * 6 + i * 12.4, -37 + 10.8 * row)), 24) for i in range(int((c1 - c0) / 12.4) + row % 2)]

@piece('BigHouse')
def f():
    stony(); PANE.clear(); r = random.Random(8); c = ((HX, -HY), (HX, HY), (-HX, HY), (-HX, -HY)); [stones(c[i], c[(i + 1) % 4], r) for i in range(3)]; stones((-HX, -HY - 8), (HX, -HY - 8), r)      # those of the gable stand further out: inside the stairs to the cellar go down along them
    for along, at in ((1, HX), (1, -HX), (0, HY), (0, -HY)):
        h = HY if along else HX; timbers(along, at, -h, h, [w[2] for w in WINDOWS if w[:2] == (along, at)] + ([DOORWAY] if (along, at) == (1, HX) else []), 0 if along else LAY / 2)
    for along, at, hole in WINDOWS: window(along, at, hole)
    casing(1, HX, (DOORWAY[0], DOORWAY[1], 0, DOORWAY[3])); board((HX, -52, .6), (HX, 52, .6), 32, 4, (0, 0, 1), 'Beam', .8, .1)
    for hole in (WINDOWS[0][2], WINDOWS[1][2]): # shutters, open against the wall
        for e, s in ((hole[0], -1), (hole[1], 1)):
            m = e + s * 28; [board((HX + 14., m + (i - 1) * 16, hole[2] + 1), (HX + 14., m + (i - 1) * 16, hole[3] + 1), 15.6, 2.8, (1, 0, 0), 'Fresh', .4, .2) for i in range(3)]; [board((HX + 16.7, m - 23, z), (HX + 16.7, m + 23, z), 8, 2.4, (1, 0, 0), 'Beam', .4, 0) for z in (hole[2] + 14, hole[3] - 14)]
    # two floors on their beams, open over the stairs; there the upper boards end behind the face of the rail: a body that leans on it stood on their edge, over the stairs
    for z in (0., UP):
        for y in BEAMS: y += 3 if z and y == BEAMS[0] else 0; hewn((-HX - 6 if z else -HX + 4, y, z - 15), (HX + 6 if z else HX - 4, y, z - 15), 20, 18, (0, 1, 0))
    [hewn((x, STAIR[0] - 4, UP - 14.5), (x, SKIRT + 8, UP - 14.5), 17, 14, (1, 0, 0)) for x in (UP1 - 7, WELL + 7)]
    boards_(0., -IN_X + 1, IN_X - 1, -IN_Y + 1, IN_Y - 1, [WAY], kind='Worn', worn=lambda x, y: 1. if -110 < x < 330 and -300 < y < 140 else .84); boards_(UP, -IN_X + 1, IN_X - 1, -IN_Y + 1, IN_Y - 1, [(UP1, WELL, STAIR[0], SKIRT)], kind='Pale'); [board((x, WAY[2] + 2, -2.6), (x, WAY[3] - 1, -2.6), 25, 5, (0, 0, 1), 'Pale' if x < 0 else 'Worn', .5, 0) for x in (WAY[0] - 12, WAY[1] + 12)]; [shade(board((x, STAIR[0] + 1, UP - 3.1), (x, STAIR[1] - 1, UP - 3.1), 25, 5, (0, 0, 1), 'Pale', .5, 0), .68) for x in (UP1 - 13, WELL + 13)]
    flight(UP0, 0., UP1, UP, *STAIR, 16)
    # under them the way to the cellar: boards from their outer string to the floor, so that nobody steps into the opening from the side; one comes to it from behind the post
    k = UP / (UP0 - UP1); clip(hewn((UP0 + 4, SKIRT - 1.5, -9), (UP1 - 2, SKIRT - 1.5, UP - 13), 27, 7, (0, 1, 0), 'Fresh', wave=.25), -.2)
    for x, d in widths(18, UP0 - 14, 18): o = board((x, SKIRT, -1.5), (x, SKIRT, (UP0 - x + d / 2) * k - 9), d - .3, 2.6, (0, 1, 0), 'Fresh', .35, .1); [setattr(v.co, 'z', min(v.co.z, ((UP0 - v.co.x * 100) * k - 9) * .01)) for v in o.data.vertices]
    a, b = Vector((UP0 + 2, SKIRT - 1, 2)), Vector((UP1 + 4, SKIRT - 1, UP)); hewn(a, a + Vector((0, 0, 104)), 10, 10, (1, 0, 0)); hewn(a + Vector((8, 0, 92)), a.lerp(b, .59) + Vector((0, 0, 92)), 8, 6, (0, 1, 0), wave=.3); [hewn(a.lerp(b, t) + Vector((0, 0, -6)), a.lerp(b, t) + Vector((0, 0, 90)), 6, 6, (0, 1, 0), wave=.2) for t in (.2, .39, .56)]
    pipe(path((8, STAIR[0] + 24, 250), (8, STAIR[0] + 24, 232), (8.6, STAIR[0] + 24, 224), (8, STAIR[0] + 24, 221.5), n=4), .45, bare(), 6, (.2, 40)); box((8, STAIR[0] + 24, 248.4), (5, 5, .9), bare())      # the hook the lantern hangs on, over the first step: seen from the hall
    hold = lambda x, h=86.: Vector((x, SKIRT - 7, LAND[2] * (x - DIVE) / (LAND[0] - DIVE) - 16 + h)); hewn(hold(6), hold(236), 6, 5, (0, 1, 0), wave=.25)      # a rail along them, from the post down to the landing; on short arms out of the wall
    for x in (34, 100, 166, 228): hewn(hold(x, 81) + Vector((0, 9, -4)), hold(x, 81) + Vector((0, -1.5, 3)), 4, 4, (1, 0, 0), wave=.1)
    hewn((14, SKIRT + 1, 0), (14, SKIRT + 1, UP - 25), 12, 12, (1, 0, 0)); rail([(UP1 + 6, STAIR[1] + 6, UP), (WELL + 4, STAIR[1] + 6, UP), (WELL + 4, -IN_Y + 8, UP)])
    # the rooms: hall, work, fun, sleep; upstairs two
    daubed(0, WALL1, -IN_X + 1, WALLB, 0., UP - 24, []); daubed(0, WALL1, WALLB, IN_X - 1, 0., UP - 24, [(-36, -36 + LEAF, 206.), (180, 180 + LEAF, 206.)]); daubed(1, WALLB, -IN_Y + 1, WALL1 - 6.4, 0., UP - 24, [(-120, -120 + LEAF, 206.)]); daubed(1, WALLC, WALL1 + 6.4, IN_Y - 1, 0., UP - 24, [])
    daubed(0, WALL2, -IN_X + 1, IN_X - 1, UP, lambda x: min(TIE, roof_at(abs(x)) - 8), [(-42, -42 + LEAF, UP + 206.)]); partition(0, WALL2, 8 - KNEE, KNEE - 8, TIE, lambda x: roof_at(abs(x)) - 8, [])      # plaster to the height of the tie beams, boards above
    # the roof on its ridge and plates; collars high over the head, for a lamp to hang from
    ridge_ = roof_at(0) - 20; k = RISE / HX; [gable(g) for g in (-1, 1)]
    hewn((0, -HY - 44, ridge_ + 2), (0, HY + 44, ridge_ + 2), 20, 18, (0, 0, 1)); [hewn((s * HX, -HY - 44, TOP + 5), (s * HX, HY + 44, TOP + 5), 15, 17, (0, 0, 1)) for s in (-1, 1)]
    for y in (-HY + 4, HY - 4): hewn((0, y, GABLE[3] + 8), (0, y, ridge_ - 6), 15, 12, (0, 1, 0))
    for y in (-370, -230, -90, 180, 330): hewn((-170, y, 600), (170, y, 600), 15, 13, (0, 1, 0)); hewn((0, y, 606), (0, y, ridge_ - 6), 12, 12, (0, 1, 0)); [hewn((s * 200, y, TOP + 4 + RISE * (1 - 200 / HX) - 4), (s * 8, y, ridge_ - 6), 13, 13, (0, 1, 0), wave=.3) for s in (-1, 1)]
    for s in (-1, 1): slope((s * (HX + BACK_), TOP + 14 - k * BACK_), (0, roof_at(0)), 25, 1.6 if s > 0 else 2.0)
    for s in (-1, 1): board((s * 7, -HY - SIDE_ - 2, roof_at(0) + 5.2), (s * 7, HY + SIDE_ + 2, roof_at(0) + 5.2), 21, 2.8, Vector((s * k, 0, 1)), 'Beam', .5, .1)
    hs.TOP = 252. # the porch has a roof of its own under the eaves
    at2, up2 = slope((HX + FRONT, roof_at(HX + FRONT)), (HX + 9, 265.8), 9, 2.3); board((HX + 12, -HY - 40, 274), (HX + 12, HY + 40, 274), 14, 3, (1, 0, .5), 'Beam', .5, .1); k0 = len(parts); hs.porch_(r); hs.TOP = TOP
    for o in parts[k0:]: # posts and railing have stood in the same weather as the logs: greyer, and dark where the splashes from the deck reach them
        for i, m in enumerate(o.data.materials):
            if m and (m == wood('Hewn') or any(m == peel(j) for j in range(4))): o.data.materials[i] = aged(m, .80)
        z = [v.co.z * 100 for v in o.data.vertices]
        if min(z) < 0 and max(z) > 60 and o.data.materials[0] == aged(wood('Hewn'), .80):
            n = len(o.data.materials); [o.data.materials.append(damp(wood('Hewn'), k, w)) for k, w in ((.44, 2), (.62, 1))]
            for f in o.data.polygons:
                if f.material_index == 0 and f.center.z * 100 < 22: f.material_index = n + (f.center.z * 100 > 5)
    chimney(r); hs.room()
    x, z = HX + 178, -12. # the step to the porch: treads on solid cheeks, a riser under each
    for i in range(3): board((x + 27.6 + i * 30, -57, z - 15 * (i + 1) - 13), (x + 27.6 + i * 30, 57, z - 15 * (i + 1) - 13), 17, 3.4, (1, 0, 0), 'Deck', .5, .1); box((x + 13 + i * 30, 0, z - 15 * (i + 1) - 24), (28, 104, 36), once('stepdark', lambda: flat('StepShade', (.03, .025, .02), .95)))
    for s in (-1, 1): hewn((x + 2, s * 64, z - 22), (x + 104, s * 64, z - 60), 38, 11, (0, s, 0), 'Fresh', wave=.4)
    woodshed()
    p = (-150, HY + 34, 238); hewn((p[0], HY + 6, p[2] - 8), (p[0], HY + 40, p[2] - 8), 9, 9, (0, 0, 1), wave=.2); hewn((p[0], HY + 9, p[2] - 46), (p[0], HY + 32, p[2] - 13), 7, 7, (1, 0, 0), wave=.2) # an arm with a knob of burnt clay: here the cable comes to the house
    turned((p[0], p[1], p[2] - 4), [(3.2, 0), (4.6, .6), (4.4, 2.4), (2.6, 3.4), (2.6, 5), (4.2, 6), (4.4, 7.6), (3, 9.2), (.4, 9.8)], once('fired', None), n=20)
    print('WW points', POINTS, flush=True)

@piece('BigHousePanes')
def f():
    if not PANE: pieces['BigHouse'](); parts.clear()
    [shape('pane', q, [(0, 1, 2, 3)], once('pane', window_glass), [[(0, 0), (1, 0), (1, 1), (0, 1)]]) for q in PANE]

@piece('HouseInnerDoor')
def f(): # four boards on two ledges and a brace, straps of iron, a wooden latch
    W, H = LEAF - 6., 202.; [board((0, y, 2.6), (0, y, H), d - .3, 3.6, (1, 0, 0), 'Fresh', .5, .15) for y, d in widths(.6, W, 20)]
    for z in (32, 164): board((-3.1, 4, z), (-3.1, W - 4, z), 13, 2.6, (1, 0, 0), 'Beam', .6, 0); box((2.2, 27, z), (.8, 53, 4.6), bare()); [bolt((2.5, y, z), (1, 0, 0), .8) for y in (8, 26, 44)]; rod((2., -.6, z - 6), (2., -.6, z + 6), 1.6, bare(), 10)
    board((-3.0, 9, 40), (-3.0, W - 9, 156), 11, 2.4, (1, 0, 0), 'Beam', .5, 0)
    for s in (-1, 1): x = 1.9 if s > 0 else -4.2; pipe(path((x, W - 12, 92), (x + s * 5, W - 12, 97), (x + s * 5, W - 12, 111), (x, W - 12, 116), n=4), 1.2, cut_(), 9, (.2, 40))
    board((-5.6, W - 32, 122), (-5.6, W + 3, 122), 4.6, 2.2, (1, 0, 0), 'Beam', .5, 0)

if __name__ == '__main__': run(('BigHousePanes', 'HouseInnerDoor'))
