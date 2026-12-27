"""The battery for the house (BatteryH): a closed cabinet of the family of 05 and 06, small enough for the cellar of the big house. 1 m along the wall, 70 cm deep, 2 m high with the head
of its cable; nothing in it turns, one bar of five lamps tells how full it is.
  python homecell.py -- [BatteryHBig]      writes Art/genesis/works/GX_BatteryHBig.glb, GX_BatteryHReady.glb, GX_BatteryHCharge1.glb to 5, as bigworks.py does
Its back is flat and stands against the wall, its front looks along +X. It is made looking along -Y, as the large ones are, and turned at the end."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from modern import *
import bigworks, works, bigdrill
from bigpower import lights, CHARGE
pieces.clear()
bigworks.APART['BatteryHBig'] = dict(Ready='BatteryHReady', **CHARGE('BatteryH'))
@piece('BatteryHBig', 2048)
def f():
    X, y0, y1, z0, T = 46, -23, 31, 12, 152   # the frame, a finger behind the covers
    # it stands on two runners with four feet, off the damp floor
    for x in (-34, 34): soft(box((x, 3, 8), (14, 56, 8), S('dark')), .8, 2); [lathe((x, y, 0), [(6.4, 0), (6.4, 1.6), (5, 2.4), (2.2, 2.8), (2.2, 5)], S('rubber'), 'z', 28) for y in (-17, 24)]
    frame(-X, X, y0, y1, z0, T, 6); box((0, (y0 + y1) / 2, (z0 + T) / 2), (2 * X - 4, y1 - y0 - 4, T - z0 - 4), S('ink'))
    # the back, flat at 35 against the wall: a sheet between two vents, the plate where a cable comes in from behind, the maker's plate
    wall('left', (X, y1, z0), [2 * X], [(30, ['vent']), (T - z0 - 54, ['plain:paint2']), (24, ['vent'])]); yb = y1 + 2.4; soft(box((-20, yb + .5, 62), (30, 1.6, 20), S('dark')), .4, 2)
    for x in (-27, -13): lathe((x, yb + 1.1, 62), [(5.2, 0), (5.2, .5), (3.6, .5), (3.6, -.4)], S('zinc'), 'y', 6); lathe((x, yb + .9, 62), [(3.4, 0), (3.4, .3)], S('rubber'), 'y', 24)
    [bolt((-20 + i * 12.6, yb + 1.1, 62 + k * 7.6), 'y', S('zinc'), .5) for i in (-1, 1) for k in (-1, 1)]; plate_((22, yb + .4, 66), 'left', 24, 13, ('WILDWORKS', ''), ('HOUSE BATTERY', ''), ('6000 kWs', '400 V')); sign((22, yb + .5, 92), pi / 2, 12); [bolt((x, yb, z), 'y', S('zinc'), .6) for x in (-41, 41) for z in (47, 86, 124)]
    # the front: a wide door over a vent, and beside it the narrow panel with all one looks at and touches
    m = 13; h = T - z0; low = 30; wall('right', (-X, y0, z0), [X + m], [(low, ['vent']), (h - low, ['door'])])
    px = (m + X) / 2; w = X - m; soft(box((px, y0 - 2, z0 + h / 2), (w - 1.2, 6, h - 1.2), S('panel')), 1., 3); yf = y0 - 5
    bh, bz = 13, T - 9; soft(box((px, yf - .3, bz - 2.5 * bh), (15, 2.4, 5 * bh + 5), S('ink')), .9, 3); [box((px, yf - 1.7, bz - i * bh), (13.4, 1., 1.), S('dark')) for i in range(6)]
    plate_((px, yf, 68), 'right', 22, 12, ('WILDWORKS', ''), ('HOUSE BATTERY', ''), ('6000 kWs', '400 V')); stop((px + 8.4, yf, 53), -pi / 2); soft(box((px - 7, yf - .8, 53), (9, 2, 11), S('dark')), .5, 2); soft(strut((px - 7, yf - 1.6, 49), (px - 7, yf - 3.4, 56.4), sq(3, 2), S('alu'), (1, 0, 0)), .4, 2)   # the main switch
    soft(box((px, yf - 1.4, 31), (24, 4, 24), S('dark')), 1.2, 3); lathe((px, yf - 3.2, 31), [(7, 0), (7, -1.6), (5.6, -2), (5.6, .4)], S('steel'), 'y', 36); lathe((px, yf - 3.6, 31), [(5.4, 0), (5.4, -.5)], S('ink'), 'y', 30); [lathe((px + 2.7 * cos(a), yf - 3.8, 31 + 2.7 * sin(a)), [(.8, 0), (.8, -.7)], S('copper'), 'y', 14) for a in (pi / 2, pi * 7 / 6, pi * 11 / 6)]; [bolt((px + i * 9.6, yf - 3.4, 31 + k * 9.6), 'y', S('zinc'), .9, -1) for i in (-1, 1) for k in (-1, 1)]
    sign((-X + 17, y0 - 3.1, z0 + low + 24), -pi / 2, 13); strip((-X + 5, y0 - 3.4, T - 5), (m - 5, y0 - 3.4, T - 5), 'right', 'LedGreen', 2.)
    # it sheds its heat at both sides: upright ribs in a sunk field
    for s in (-1, 1):
        box((s * (X + .4), 5.5, z0 + h / 2), (1.6, 54, h - 2), S('panel')); n = 9; [soft(box((s * (X + 2.2), 5.5 + (i - (n - 1) / 2) * 5.6, z0 + h / 2), (3.4, 1.4, h - 24), S('dark')), .4, 2) for i in range(n)]; [soft(box((s * (X + 1.6), 5.5, z), (2.4, 53, 5), S('paint')), .6, 2) for z in (z0 + 6, T - 6)]
    # the lid, sheet folded down at its edges; two eyes to lift it by; at the back edge the head the cable is tied to
    soft(box((0, 4, T + 1.8), (2 * X + 7, 62, 4.4), S('paint')), 1.2, 3); [eye((x, -14, T + 4)) for x in (-32, 32)]
    hx, hy = 32, 22; soft(box((hx, hy, T + 6), (19, 19, 5), S('dark')), 1., 3); [bolt((hx + i * 7.4, hy + k * 7.4, T + 8.5), 'z', S('zinc'), .9) for i in (-1, 1) for k in (-1, 1)]
    bigdrill.head((hx, hy, T + 18.2), 2.6); lathe((hx, hy, T + 4), [(2.6, 0), (2.6, 14)], S('dark'), 'z', 24)
    lights(Ready=('LedGreen',)); [([box((px, yf - 1.8, bz - (4.5 - i) * bh + (j - 1.5) * 2.8), (10.6, .9, 1.9), lit('LedGreen')) for j in range(4)], G(f'Charge{i + 1}')) for i in range(5)]
    set_down(0, (0, 0, 0), pi / 2); x, y, z = bigdrill.HEADS.pop(); bigdrill.HEADS.append((-y, x, z)); print('HEAD', bigdrill.HEADS[-1])
if __name__ == '__main__': bigworks.go()
