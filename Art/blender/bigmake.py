"""The machines that were as small as a table, now of the size of the furnace and the assembler: they stand on the same skid, take from the belt at the same three mouths and give it back at the same one.
  python bigmake.py -- SynthBig        WW_FILM, WW_OUT, WW_QUICK as in bigworks.py
Same ground rules as modern.py: three darks to a machine, yellow where hands and feet must take care, what turns, slides or lights up is a model of its own."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bigpower import *
import bigworks, works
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
if __name__ == '__main__': bigworks.go()
