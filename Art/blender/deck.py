"""What the player's factory stands on, in the look of the machines: Platform (8 x 8 m, its top at 0), Ramp (8 m along X, from 0 up to 400) and Column (one metre, 0 to -100, which the
game stretches down to the ground; so nothing on it may have a height of its own: no bolts, no plates across). Black steel round slabs of worn concrete, a ribbed sheet to be seen from below.
  python deck.py -- [Platform Ramp Column]      writes Art/genesis/works/GX_<Name>.glb
They take the place of the green ones of items.py. One plugs into the next: the sides stand at 400 sharp, what is bolted on lies in the hollow of the channel. The platform's middle goes
down to -50, where the game hangs the column; everything else ends at -44.
Only a quarter is made and baked, so that the sheet has four times the pixels; it is turned (Platform) or mirrored (Ramp) into the other three. What lies on an axis belongs to one quarter."""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from modern import *
import steel, bigworks, works
pieces.clear(); steel.SPARE = {'dark': .5, 'zinc': .5}
H = 400; P = (H - 9.6) / 2   # half a side; a slab
def side(L, turned): # a channel on its side along the edge, its hollow outward, bolted to the beam behind it
    q = len(parts); w, t, z1, z0 = 9., 1.5, -.3, -27.; soft(strut((0, H - w, 0), (L, H - w, 0), [(-y, z) for y, z in reversed([(0, z0), (w, z0), (w, z0 + t), (t, z0 + t), (t, z1 - t), (w, z1 - t), (w, z1), (0, z1)])], S('dark')), .25)
    if min(v.co.y for v in parts[-1].data.vertices) < (H - w - 1) * .01: [setattr(v.co, 'y', 2 * (H - w) * .01 - v.co.y) for v in parts[-1].data.vertices]; parts[-1].data.flip_normals()
    for x in (50, 150, 250, 350): [bolt((x, H - w + t, z), 'y', S('zinc'), 1.5) for z in (-8.5, -18.5)]
    [soft(box((x, H - w / 2 + .3, -13.6), (1.4, w - 1.6, 23), S('dark')), .2) for x in (100, 200, 300)]
    if turned: # the other edge: x and y change places
        for o in parts[q:]:
            for v in o.data.vertices: v.co.x, v.co.y = v.co.y, v.co.x
            o.data.flip_normals()
Z = -27 - 8.5 + .2
def girder(a, b): soft(strut((*a, Z), (*b, Z), hbeam(16, 17, 1.6), S('dark')), .2)
def bed(cups=False): # slabs with an open joint; under them the ribbed sheet they were poured on; the edge and the beams of the ring
    for i in (0, 1):
        for j in (0, 1): soft(box(((i + .5) * P, (j + .5) * P, -4.6), (P - 1.5, P - 1.5, 9.2), S('slab')), .9, 2)
    if cups: [lathe(((i + .5) * P + x, (j + .5) * P + y, -.6), [(4.4, 0), (4.4, .70), (3.6, .70), (3.4, .0)], S('steel'), 'z', 20) for i in (0, 1) for j in (0, 1) for x in (-62, 62) for y in (-62, 62)]   # where the crane took hold of it
    n = 13; q = (H - 10) / n; low, high = (-31, -26.9) if cups else (-13.6, -9.4)   # a platform's sheet lies low: the footing of a machine, 26 deep, ends above it
    prof = [(0, low)]
    for i in range(n): y = i * q; prof += [(y + q * .16, low), (y + q * .30, high), (y + q * .70, high), (y + q * .84, low)]
    beam(prof + [(H - 10, low), (H - 10, high + 1), (0, high + 1)], 0, H - 10, S('zinc')); side(H, False); side(H - 9, True); girder((0, H - 13), (H - 4, H - 13)); girder((H - 13, 0), (H - 13, H - 21))
@piece('Platform', 4096)
def f():
    bed(True); girder((8.2, 0), (H - 21, 0)); girder((8.2, 195), (H - 21, 195))
    [bolt((H - 13 + i * 5, y + j * 11, Z - 8.7), 'z', S('zinc'), 1.4, -1) for y in (195,) for i in (-1, 1) for j in (-1, 1)]
    soft(box((16.6, 16.6, -45.3), (33.2, 33.2, 3.4), S('dark')), .3); soft(box((14.5, 14.5, -48.4), (29, 29, 3.2), S('dark')), .2); [bolt((x, y, -47), 'z', S('zinc'), 1.6, -1) for x, y in ((30.9, 11), (30.9, 30.9), (11, 30.9))]   # the head the column hangs on
@piece('Ramp', 4096)
def f():
    bed(); girder((0, 130), (H - 21, 130)); girder((195, 0), (195, 122)); girder((195, 138), (195, H - 21)); [soft(box((x, 130, -20.3), (14, 14, 13.6), S('dark')), .3) for x in (70, 195, 320)]
    [soft(box((20 + 39 * i, (H - 30) / 2, .5), (4.4, H - 30, 2.2), S('dark')), .5, 2) for i in range(10)]   # bars for the foot and the wheel
    soft(box((H / 2, H - 14, .25), (H - .6, 9, 1.3), S('yellow')), .3); soft(box((H - 11, (H - 20) / 2, .25), (9, H - 20, 1.3), S('hazard')), .0001)
@piece('Column', 1024)
def f(): soft(strut((0, 0, 0), (0, 0, -100), hbeam(56, 52, 2.8), S('dark'), (1, 0, 0)), .5, 2)   # as stout as the old one
@piece('ColumnHead', 1024)
def f(): # hangs with the column under a high deck: a collar and four stays to the beams that cross in the middle
    for x, y, a, b in ((0, 1, 60, 7), (0, -1, 60, 7), (1, 0, 7, 52), (-1, 0, 7, 52)): soft(box((x * 29.4, y * 31.4, -128), (a if x == 0 else 3, 3 if x == 0 else b, 26), S('dark')), .3)
    for x, y, r in ((1, 0, 26), (-1, 0, 26), (0, 1, 28), (0, -1, 28)):
        side_ = (0, 1, 0) if x else (1, 0, 0); soft(strut((x * r, y * r, -128), (x * 164, y * 164, 4), hbeam(14, 14, 1.6), S('dark'), side_), .2); soft(box((x * 158, y * 158, 4.2), (30 if x else 20, 20 if x else 30, 3), S('dark')), .2)
        [bolt((x * 158 + (u * 11 if x else u * 7), y * 158 + (v * 7 if x else v * 11), 2.7), 'z', S('zinc'), 1.4, -1) for u in (-1, 1) for v in (-1, 1)]
@piece('ColumnFoot', 1024)
def f(): # where the column stands: its plate on a bed of mortar, four anchors, two ribs; 0 is the ground, on a deck nothing comes through
    soft(box((0, 0, -5), (104, 104, 18), S('concrete')), 1., 2); soft(box((0, 0, 5.4), (88, 88, 3.2), S('dark')), .3); [(lathe((x * 36, y * 36, 7), [(0, 0), (5.6, 0), (5.6, .8), (0, .8)], S('zinc'), 'z', 28), bolt((x * 36, y * 36, 7.8), 'z', S('zinc'), 3.2, 2.6), rod((x * 36, y * 36, 7), (x * 36, y * 36, 14), 1.7, 'zinc', 12)) for x in (-1, 1) for y in (-1, 1)]
    [soft(strut((x * 26, y * 20, 7), (x * 41, y * 20, 7), [(-.8, 0), (.8, 0), (.8, 16), (-.8, 16)], S('dark')), .2) for x in (-1, 1) for y in (-1, 1)]
def whole(o, name): # four of the quarter; the ends that meet on an axis go
    b = bmesh.new(); b.from_mesh(o.data); gone = [f for f in b.faces if any(all(abs(v.co[i]) < .0013 for v in f.verts) and abs(f.normal[i]) > .9 for i in (0, 1))]; bmesh.ops.delete(b, geom=gone, context='FACES'); b.to_mesh(o.data); b.free(); D = lambda x, y: Matrix.Diagonal((x, y, 1, 1))
    ways = [Matrix.Rotation(pi / 2 * i, 4, 'Z') for i in (1, 2, 3)] if name == 'Platform' else [D(-1, 1), D(1, -1), D(-1, -1)]; o = join([o] + [steel.copy(o, m) for m in ways], o.name)
    if name == 'Ramp': # leant over, not turned: its ends stay plumb and meet the next platform without a gap
        for v in o.data.vertices: v.co.z += (v.co.x + H * .01) / 2
    weighted(o); print(f'{name}: {len(gone)} ends taken off'); return o
if __name__ == '__main__':
    for name, (make, size) in pieces.items():
        if works.only and name not in works.only: continue
        works.random.seed(sum(map(ord, name))); make(); o = one(name, works.OUT / 'sheets', size); o.hide_set(False); o = whole(o, name) if name in ('Platform', 'Ramp') else o; steel.tell(o); send([o], works.OUT / f'GX_{name}.glb'); bpy.data.objects.remove(o)
