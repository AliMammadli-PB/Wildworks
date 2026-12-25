"""The machines that were as small as a table, now of the size of the furnace and the assembler: they stand on the same skid, take from the belt at the same three mouths and give it back at the same one.
  python bigmake.py -- SynthBig        WW_FILM, WW_OUT, WW_QUICK as in bigworks.py
Same ground rules as modern.py: three darks to a machine, yellow where hands and feet must take care, what turns, slides or lights up is a model of its own."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bigpower import *
import bigworks, works
from plant import cords
pieces.clear(); F = 24
def link(X0, X1, mouths=(-66.5, 0, 66.5)): # from the hoods over the belts into the house
    soft(box(((X0 + X1) / 2, 0, 66), (X1 - X0, 206, 76), S('dark')), .6)
def hall(x0, x1, y0, y1, T, front, base=108): # a house on the skid. front: (left, right) of the opening. The belts run in and out below base, so the sheets there are whole
    frame(x0, x1, y0, y1, F, T); box(((x0 + x1) / 2, (y0 + y1) / 2, F + 1), (x1 - x0, y1 - y0, 3), S('dark')); w = y1 - y0
    for x, s, face, at in ((x0, -1, 'back', (x0, y1, base + 2)), (x1, 1, 'front', (x1, y0, base + 2))):
        soft(box((x + s * 1.4, (y0 + y1) / 2, (F + base) / 2 + 1), (3, w - 6, base - F - 4), S('panel')), .4); bolts((x + s * 3, (y0 + y1) / 2, (F + base) / 2), 'x', w - 22, base - F - 16, 5, 2, r=.9, s=s); wall(face, at, [w / 2] * 2, [(T - base - 64, ['plain', 'plain']), (60, ['vent', 'plain'] if s > 0 else ['plain', 'vent'])])
    wall('left', (x1, y1, F + 2), [(x1 - x0) / 2] * 2, [(T - F - 74, ['door', 'door']), (68, ['vent', 'vent'])])

# ---- the molecular assembler: a clean, bright chamber, a bed of light, a bridge over it that carries the needles
bigworks.APART['SynthBig'] = dict(Head='SynthHead', FanA='SynthFanA', FanB='SynthFanB', Ready='SynthReady', Run='SynthRun')
@piece('SynthBig', 4096)
def f():
    skid(146, 194); gates('blue2'); out('blue2'); x0, x1, y0, y1, T = -104, 104, -58, 182, 300; A, B = -94, 40; hall(x0, x1, y0, y1, T, (A, B)); link(-113, x0 - 3); link(x1 + 3, 130); roof(x0, x1, y0, y1, T, 2)
    wall('right', (x0, y0 - 5, 236), [104, 104], [(62, ['plain', 'plain'])]); wall('right', (B + 6, y0, F + 2), [x1 - B - 6], [(208, ['plain'])]); [soft(box((x, y0 + 6, 130), (12, 16, 210), S('dark')), 1.) for x in (x0 + 5, B)]; soft(box(((A + B) / 2, y0 + 4, 231), (B - A + 10, 16, 10), S('dark')), 1.)
    # the chamber
    m = (A + B) / 2; w = B - A; box((m, 62, 130), (w + 8, 4, 212), S('white')); [box((x, 0, 130), (3, 120, 212), S('white')) for x in (A - 2, B - 4)]; box((m, 0, 233), (w, 120, 3), S('white')); box((m, 0, F + 3), (w, 120, 2), S('steel')); [box((m, y, 230.4), (w - 26, 9, 2.4), lit('Tube')) for y in (-34, 4, 42)]
    [box((m - w / 2 + w * (i + .5) / 4, 59.6, 130), (.8, .8, 200), S('ink')) for i in range(4)]; q = len(parts); [slats((0, 0, 0), -pi / 2, 44, 22, 6, 'dark')]; set_down(q, (m, 59, 52))
    # the bed: a heavy table on four soft feet, light from below, what is being built lies on it in rows
    soft(box((m, 0, 60), (92, 78, 56), S('panel')), 2, 2); [lathe((m + a * 38, b * 30, F + 4), [(7, 0), (7, 4), (5, 4), (5, 6)], S('rubber'), 'z', 28) for a in (-1, 1) for b in (-1, 1)]; [box((m + a * 23, -39.4, 60), (43, 1, 46), S('white')) for a in (-1, 1)]; [soft(box((m + a * 23, -40.6, 77), (16, 2, 2), S('steel')), .5) for a in (-1, 1)]; soft(box((m, 0, 92), (108, 92, 8), S('gloss')), 1.2, 2); box((m, 0, 96.4), (80, 62, 1), lit('Bed'))
    r = random.Random(14); [(soft(box((m - 32 + 12.8 * i, -22 + 14.6 * j, 97.8), (9.4, 9.4, 1.8), S('dark')), .3), box((m - 32 + 12.8 * i, -22 + 14.6 * j, 99), (6.4, 6.4, .9), S('copper' if (i + j) % 2 else 'steel')), [box((m - 32 + 12.8 * i + k * 3.9, -22 + 14.6 * j, 98.8), (.5, 6, .5), S('copper')) for k in (-1, 1)]) for i in range(6) for j in range(4) if r.random() < .86]
    for s in (-1, 1): # two rails the bridge runs on
        [soft(box((m + s * 58, y, 118), (9, 9, 52), S('dark')), .8) for y in (-38, 38)]; soft(box((m + s * 58, 0, 148), (12, 100, 9), S('dark')), 1.); box((m + s * 58, 0, 153.4), (4, 98, 2), S('steel')); [box((m + s * 58, y, 154), (7, 3, 6), S('rubber')) for y in (-47, 47)]
    q = len(parts); [soft(box((m + s * 58, 0, 160), (15, 26, 11), S('panel')), 1.2, 2) for s in (-1, 1)]; soft(box((m, 0, 172), (128, 18, 15), S('white')), 1.6, 2); box((m, -9.6, 175), (116, 1.4, 2.4), S('steel')); box((m, -9.6, 168), (116, 1.4, 2.4), S('steel')); strip((m - 54, -9.4, 178.6), (m + 54, -9.4, 178.6), 'right', 'Calm', 1.4)
    soft(box((m - 12, -16, 168), (30, 13, 34), S('panel')), 1.6, 2); sign((m - 12, -22.7, 174), -pi / 2, 10); soft(box((m - 12, -13, 142), (22, 18, 20), S('gloss')), 1.4, 2); lathe((m - 12, -13, 120), [(4, 0), (8, 3), (8, 12)], S('dark'), 'z', 28); [lathe((m - 12 + 4.4 * k, -13 + abs(k) * 1.2, 100.6 + abs(k) * 3), [(.25, 0), (.45, 6), (1.3, 8), (1.3, 22)], S('copper'), 'z', 14) for k in (-1, 0, 1)]
    hose([(m - 12, -6, 184), (m - 6, 4, 200), (m + 18, 8, 204), (m + 40, 6, 192), (m + 48, 2, 180)], 2.2, 'black', 12); G('Head', (m, 0, 172))
    [strut((m + s * 58, 47, 159), (m + s * 58, 60, 159), sq(3), S('dark')) for s in (-1, 1)]; lathe((m, 40, 224), [(5, 0), (9, -6), (9, -10)], S('dark'), 'z', 28)
    # a rail before it, on its own feet
    [strut((A + 4, y0 - 1, z), (B - 7, y0 - 1, z), sq(3.4, 2.4), S('yellow')) for z in (72, 112)]; [(strut((x, y0 - 1, F), (x, y0 - 1, 113), sq(3.4), S('yellow'), (1, 0, 0)), box((x, y0 - 1, F + 1), (9, 7, 1), S('yellow')), [bolt((x + s * 3, y0 - 1, F + 1.5), 'z', S('zinc'), .8) for s in (-1, 1)]) for x in (A + 5.6, m, B - 8.6)]
    # who runs it
    c = (B + 6 + x1) / 2; desk((c, y0 - 2.9, 176), 'right', 50, 34, 1); stop((c + 14, y0 - 2.8, 136), -pi / 2); plate_((c - 8, y0 - 2.9, 136), 'right', 20, 13, ('WILDWORKS', '14'), ('MOLECULAR ASSEMBLER', ''), ('120 kW', '400 V'), ('50 Hz', 'No 14-0021')); soft(box((c, y0 - 4, 76), (48, 4, 50), S('panel')), .8, 2); [bolt((c + a * 21, y0 - 6.2, 76 + b * 22), 'y', S('zinc'), .9, -1) for a in (-1, 1) for b in (-1, 1)]; sign((c, y0 - 6.4, 78), -pi / 2, 20, 'mind')
    title('14', (x0 + 30, y0 - 8.6, 266), 'right', 38); strip((A - 4, y0 - 8.4, 241), (B + 6, y0 - 8.4, 241), 'right', 'LedGreen', 2.4)
    # its gases: three bottles in a rack, thin copper lines up to the chamber
    gx, gy = -100, -134; box((gx, gy + 12, 88), (76, 2, 128), S('dark')); box((gx, gy, 26), (76, 28, 4), S('dark')); [strut((gx + a * 37, gy + 12, F), (gx + a * 37, gy + 12, 154), sq(5), S('dark'), (1, 0, 0)) for a in (-1, 1)]
    for i, k in enumerate(('paint', 'gloss', 'tint')): x = gx + (i - 1) * 24; drum((x, gy, 28), 10, 116, k, 'z', 36, .55); lathe((x, gy, 144), [(3.4, 0), (3.4, 5), (2, 6), (2, 11)], S('copper'), 'z', 20); wheel((x, gy, 156), (0, 0, 1), 4, 'red' if i == 0 else 'dark'); gauge((x, gy - 3.6, 151), -pi / 2, 3.4); lathe((x, gy, 60), [(10, 0), (10.6, 0), (10.6, 4), (10, 4)], S('yellow' if i == 0 else 'steel'), 'z', 36); tube([(x, gy + 2, 151), (x, gy + 9, 151), (x, gy + 9, 200 + 8 * i), (x, y0 - 10, 200 + 8 * i), (x0 + 6, y0 - 10, 200 + 8 * i), (x0 + 6, y0 + 1, 200 + 8 * i)] if i != 1 else [(x, gy + 2, 151), (x, gy + 9, 151), (x, gy + 9, 208), (x, y0 + 1, 208)], .9, S('copper'), 12)
    [strut((gx - 37, gy - 11.4, z), (gx + 37, gy - 11.4, z), sq(1.4, 4), S('yellow')) for z in (58, 112)]; [strut((gx + a * 37, gy - 11.4, z), (gx + a * 37, gy + 12, z), sq(1.4, 4), S('yellow')) for z in (58, 112) for a in (-1, 1)]
    # air: two filters on the roof, each with its fan, a short stack for what the needles give off
    for x, n in ((-52, 'FanA'), (52, 'FanB')): soft(box((x, 34, T + 24), (92, 120, 38), S('panel')), 1.6, 2); [slats((x, 34 + s * 60, T + 23), s * pi / 2, 74, 24, 6, 'dark') for s in (-1, 1)]; fan((x, 34, T + 44), 38, n)
    lathe((78, 148, T + 4), [(12, 0), (12, 3), (9, 4), (9, 70), (7, 70)], S('tint'), 'z', 36); lathe((78, 148, T + 80), [(15, 0), (15, 2), (3, 9)], S('dark'), 'z', 36); [strut((78 + 8 * cos(t), 148 + 8 * sin(t), T + 70), (78 + 8 * cos(t), 148 + 8 * sin(t), T + 81), sq(1.4), S('dark')) for t in (.5, 2.6, 4.7)]
    rail([(x0 + 4, y0 + 4), (x1 - 4, y0 + 4), (x1 - 4, y1 - 4), (x0 + 4, y1 - 4), (x0 + 4, y0 + 4)], T + 4, 88, 'dark'); beacon((x0 + 6, y0 + 6, T + 92), 4); [shade((x, y1 + 3, 246), 'left') for x in (-52, 52)]; shade((c, y0 - 3, 226), 'right')
    plugpost(); service([(-66, -160, 26), (-66, -160, 12), (111, -160, 12), (111, 168, 12), (111, 168, 430)], (-7, 0, 0)); box((m, y0 - 40, F + .4), (w, 60, .8), S('rubber'))
    lights(Ready=('LedGreen', 'Calm', 'Panel1'), Run=('Tube', 'Bed'))
# ---- the computer hall: two tall racks in a lit bay, between them a mast on which a carriage changes the drives
def rack(at, w, h): # units of one, two or four heights, none the same as its neighbour; at: the middle of its foot, looking along -Y
    q = len(parts); [soft(box((1.4, k * (w / 2 - 1), h / 2), (4, 2, h), S('dark')), .3) for k in (-1, 1)]; [box((1.4, 0, z), (4, w, 4), S('dark')) for z in (2, h - 2)]; [soft(box((5, k * (w / 2 - 1.8), h / 2), (4, 3.4, h - 4), S('black')), .5) for k in (-1, 1)]; z = 5.; m = w - 8
    while z < h - 13:
        kind = random.choice('bbbsdsf'); u = 8.8 if kind in 'bd' else 4.4
        if kind == 'f': box((.4, 0, z + u / 2), (.8, m, u - .4), S('ink'))
        else:
            soft(box((1, 0, z + u / 2), (2.4, m, u - .5), S('steel' if kind == 's' else 'dark')), .25); [box((2.6, k * (m / 2 - 1.6), z + u / 2), (1.4, 1.1, u * .66), S('zinc')) for k in (-1, 1)]
            if kind == 'd': [box((2.4, -m / 2 + 5 + (m - 18) * k / 8, z + u / 2), (.7, (m - 18) / 8 - .6, u - 1.6), S('zinc' if k % 2 else 'steel')) for k in range(9)]
            elif kind == 'b': slats((1.9, -4, z + u / 2), 0, m - 20, u - 2.4, 5, 'black')
            else: [box((2.3, y_ - 11 + 2.6 * k, z + u / 2), (.3, 2, 1.8), S('ink')) for y_ in (-6, 15) for k in range(7)]; cords(w / 2 - 17, z + u / 2, random.choice(((0, 1, 3), (1, 3, 4), (0, 2, 5))), random.choice((2.5, 5.)))
            [box((2.5, m / 2 - 7 + 1.9 * k, z + u * .3), (.5, 1., 1.), lit(random.choice(('LedGreen', 'LedGreen', 'LedGreen', 'LedAmber')))) for k in range(3)]
        z += u
    set_down(q, at, -pi / 2)
bigworks.APART['ServerBig'] = dict(Carriage='ServerCarriage', FanA='ServerFanA', FanB='ServerFanB', Ready='ServerReady', Run='ServerRun')
@piece('ServerBig', 4096)
def f():
    skid(146, 194); gates('blue2'); out('blue2'); x0, x1, y0, y1, T = -104, 104, -58, 182, 270; A, B = -94, 46; hall(x0, x1, y0, y1, T, (A, B)); link(-113, x0 - 3); link(x1 + 3, 130); roof(x0, x1, y0, y1, T, 2); m, w = (A + B) / 2, B - A
    wall('right', (x0, y0 - 5, 222), [104, 104], [(46, ['plain', 'plain'])]); wall('right', (B + 6, y0, F + 2), [x1 - B - 6], [(194, ['plain'])]); [soft(box((x, y0 + 6, 123), (12, 16, 196), S('dark')), 1.) for x in (x0 + 5, B)]; soft(box((m, y0 + 4, 217), (w + 10, 16, 10), S('dark')), 1.)
    box((m, 42, 122), (w + 8, 4, 196), S('ink')); [box((x, -6, 122), (3, 100, 196), S('white')) for x in (A - 2, B - 4)]; box((m, -6, 219), (w, 100, 3), S('white')); box((m, -6, F + 2), (w, 100, 2), S('dark')); [box((m, -52 + 9 * i, F + 3.4), (w - 8, 1.6, .8), S('zinc')) for i in range(4)]; box((m, -30, 216.6), (w - 26, 9, 2.4), lit('Tube'))
    for s in (-1, 1): c = m + s * 40; soft(box((c, 16, 122), (54, 44, 186), S('dark')), 1.); rack((c, -7, F + 6), 54, 182)
    # the mast between them, a chain, a carriage with a drive in its grip
    soft(box((m, 14, 122), (20, 40, 190), S('panel')), .8); [soft(box((m + s * 6, -8, 122), (3, 5, 182), S('steel')), .5) for s in (-1, 1)]; [box((m, -6.4, 34 + 6 * i), (3, 1.6, 3), S('zinc')) for i in range(30)]; [soft(box((m, -8, z), (18, 10, 7), S('dark')), .8) for z in (32, 211)]
    q = len(parts); soft(box((m, -13, 128), (19, 7, 26), S('panel')), 1.2, 2); [lathe((m + a * 6, -10, 128 + b * 9), [(2.6, -1.6), (2.6, 1.6)], S('zinc'), 'x', 20) for a in (-1, 1) for b in (-1, 1)]; soft(box((m, -21, 124), (34, 10, 5), S('yellow')), .8, 2); [soft(box((m + s * 15, -28, 124), (2.4, 10, 7), S('dark')), .5) for s in (-1, 1)]; soft(box((m, -28, 124), (25, 12, 6), S('steel')), .6); box((m, -34.2, 124), (20, .6, 3), S('ink')); box((m + 8, -34.6, 124), (2, .4, 1.2), lit('LedGreen')); strip((m - 7, -16.6, 137), (m + 7, -16.6, 137), 'right', 'Calm', 1.4); G('Carriage', (m, -13, 128))
    [strut((A + 4, y0 - 1, z), (B - 7, y0 - 1, z), sq(3.4, 2.4), S('yellow')) for z in (72, 112)]; [(strut((x, y0 - 1, F), (x, y0 - 1, 113), sq(3.4), S('yellow'), (1, 0, 0)), box((x, y0 - 1, F + 1), (9, 7, 1), S('yellow')), [bolt((x + s * 3, y0 - 1, F + 1.5), 'z', S('zinc'), .8) for s in (-1, 1)]) for x in (A + 5.6, m, B - 8.6)]
    c = (B + 6 + x1) / 2; desk((c, y0 - 2.9, 170), 'right', 48, 34, 1); stop((c + 14, y0 - 2.8, 132), -pi / 2); plate_((c - 8, y0 - 2.9, 132), 'right', 20, 13, ('WILDWORKS', '15'), ('COMPUTER HALL', ''), ('90 kW', '400 V'), ('50 Hz', 'No 15-0008')); soft(box((c, y0 - 4, 76), (42, 4, 50), S('panel')), .8, 2); [bolt((c + a * 18, y0 - 6.2, 76 + b * 22), 'y', S('zinc'), .9, -1) for a in (-1, 1) for b in (-1, 1)]; sign((c, y0 - 6.4, 78), -pi / 2, 20)
    title('15', (x0 + 30, y0 - 8.6, 246), 'right', 32); strip((A - 4, y0 - 8.4, 226.5), (B + 6, y0 - 8.4, 226.5), 'right', 'LedGreen', 2.4)
    # its cold water: a pump house of its own in front, two lagged pipes into the side of the hall
    gx, gy = -112, -124; soft(box((gx, gy, F + 58), (56, 48, 112), S('dark')), 1.); q = len(parts); cover(56, 66, 'plain'); set_down(q, (gx, gy - 24, F + 36), -pi / 2); q = len(parts); cover(56, 44, 'vent'); set_down(q, (gx, gy - 24, F + 92), -pi / 2); soft(box((gx, gy, F + 116), (62, 54, 5), S('panel')), 1.2, 2); [bolt((gx + a * 24, gy - 26, F + 36 + b * 28), 'y', S('zinc'), .9, -1) for a in (-1, 1) for b in (-1, 1)]
    for i, y in enumerate((-34, -8)): x = gx - 16 + 16 * i; duct([(x, gy + 6, F + 116), (x, gy + 6, 160 + 24 * i), (x, y, 160 + 24 * i), (x0 + 8, y, 160 + 24 * i)], 6.5, [((x, gy + 44, 160 + 24 * i), 'y')]); lathe((x, gy + 6, F + 118), [(6.5, 0), (10, 0), (10, 3), (6.5, 3)], S('zinc'), 'z', 28)
    gauge((gx + 16, gy - 27, F + 110), -pi / 2, 4.6)
    for x, n in ((-52, 'FanA'), (52, 'FanB')): soft(box((x, 62, T + 24), (92, 150, 38), S('panel')), 1.6, 2); [slats((x, 62 + s * 75, T + 23), s * pi / 2, 74, 24, 6, 'dark') for s in (-1, 1)]; fan((x, 62, T + 44), 40, n)
    rail([(x0 + 4, y0 + 4), (x1 - 4, y0 + 4), (x1 - 4, y1 - 4), (x0 + 4, y1 - 4), (x0 + 4, y0 + 4)], T + 4, 88, 'dark'); beacon((x0 + 6, y0 + 6, T + 92), 4); [shade((x, y1 + 3, 214), 'left') for x in (-52, 52)]; shade((c, y0 - 3, 214), 'right')
    plugpost(); service([(-66, -160, 26), (-66, -160, 12), (111, -160, 12), (111, 168, 12), (111, 168, 400)], (-7, 0, 0)); box((m, y0 - 40, F + .4), (w, 60, .8), S('rubber'))
    lights(Ready=('LedGreen', 'LedAmber', 'Calm', 'Panel1'), Run=('Tube',))
if __name__ == '__main__': bigworks.go()
