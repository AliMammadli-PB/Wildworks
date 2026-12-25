"""The other power stations as large works of the same family as modern.py's FuelGenBig.
  blender -b -P Art/blender/bigpower.py [-- names]       WW_QUICK=1: a look only
Same ground rules: covers of black metallic, gunmetal, a flat black frame, yellow where hands and feet must take care; what turns or lights up in the game is a model of its own (bigworks.APART)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from modern import *
import bigworks
pieces.clear(); F = 30
def lights(**own): # each group of lamps is a body of its own, so that the game can dim it
    al = list(parts)
    for name, kinds in own.items():
        q = [o for o in al if o.data.materials[0].name.split('.')[0] in ['GX_' + k for k in kinds]]; parts[:] = q; [o.data.attributes.remove(o.data.attributes['body']) for o in q if 'body' in o.data.attributes]; G(name)
    parts[:] = al; G('Body')
def house(x0, x1, y0, y1, T, core=True): # a frame, a floor, what the covers are screwed to
    frame(x0, x1, y0, y1, F, T); box(((x0 + x1) / 2, (y0 + y1) / 2, F - 2), (x1 - x0, y1 - y0, 4), S('dark'))
    if core: box(((x0 + x1) / 2, (y0 + y1) / 2, (F + T) / 2), (x1 - x0 - 6, y1 - y0 - 6, T - F - 8), S('ink'))
def roof(x0, x1, y0, y1, T, n): w = (x1 - x0) / n; [soft(box((x0 + w * (i + .5), (y0 + y1) / 2, T + 2.4), (w - 1.4, y1 - y0 + 4, 4.8), S('paint')), 1., 2) for i in range(n)]
def deck(x0, x1, y0=-190, y1=-82, D=F + 26, gate=None): # grating one walks on, a rail with a gap for the steps
    n = max(1, round((x1 - x0) / 100)); w = (x1 - x0) / n; [grate(x0 + i * w, x0 + (i + 1) * w, y0, y1, D) for i in range(n)]
    [strut((x0 + 4 + (x1 - x0 - 8) * i / n, y0 + 4, 26), (x0 + 4 + (x1 - x0 - 8) * i / n, y0 + 4, D - 3), sq(7), S('dark'), (1, 0, 0)) for i in range(n + 1)]; box(((x0 + x1) / 2, y0 + 4, D - 5), (x1 - x0, 5, 7), S('dark'))
    g = gate or (x1, x1); rail([(x0 + 2, y1 - 2), (x0 + 2, y0 + 4), (g[0], y0 + 4)], D + 2, 100, 'yellow'); gate and rail([(x1 - 2, y0 + 4), (x1 - 2, y1 - 2)], D + 2, 100, 'yellow'); gate and steps(((g[0] + g[1]) / 2, y0, 0), 'right', 3, g[1] - g[0] - 10, 19, 26)
def socket(x, y=-196): strut((x, y, 20), (x, y, 100), sq(9), S('dark'), (1, 0, 0)); soft(box((x, y - 2, 112), (30, 14, 34), S('white')), 1.4, 2); lathe((x, y - 9, 112), [(5, -3), (5, 0)], S('dark'), 'y', 18)   # where the player's wire comes in
def shade(at, face, w=46): q = len(parts); soft(box((4, 0, 1.5), (9, w, 2.4), S('dark')), .6); box((4.4, 0, 0), (5, w - 4, .8), lit('Tube')); set_down(q, at, FACE[face])   # a lamp over a door
bigworks.APART['CoalGenBig'] = dict(Fan='CoalGenFan', Wheel='CoalGenWheel', Beacon='CoalGenBeacon', Ready='CoalGenReady', Run='CoalGenRun')

# ---- burning coal: a boiler house with its elevator and stack, a hall for the turbine; 7 m long, 4 m wide, 8 m high
@piece('CoalGenBig', 4096)
def f():
    ground(340, -196, 196, deep=110); y0, y1 = -60, 190; bx0, bx1, BT = -150, 74, 600; hx0, hx1, HT = 74, 334, 290
    # the boiler house: tall, closed, its fire door on the side one walks along
    house(bx0, bx1, y0, y1, BT); roof(bx0, bx1, y0, y1, BT, 2)
    wall('right', (bx0, y0, F + 2), [112, 112], [(218, ['', 'plain:panel']), (116, ['plain', 'plain']), (116, ['vent', 'plain']), (116, ['plain', 'plain'])])
    wall('left', (bx1, y1, F + 2), [112, 112], [(218, ['door', 'door']), (116, ['vent', 'plain']), (116, ['plain', 'vent']), (116, ['plain', 'plain'])])
    wall('back', (bx0, y1, F + 2), [125, 125], [(218, ['plain', 'plain']), (116, ['plain', 'plain']), (116, ['plain', 'plain']), (116, ['vent', 'vent'])])
    wall('front', (bx1, y0, 292), [125, 125], [(74, ['plain', 'plain']), (116, ['plain', 'vent']), (116, ['plain', 'plain'])])
    # the fire: a front of cast iron, brick round the mouth, a door ajar behind bars
    c = -94; soft(box((c, y0 - 3, 141), (106, 12, 214), S('cast')), 1.6, 2)
    for z, h in ((170, 56), (92, 34)):
        box((c, y0 - 9.2, z), (66, 1, h), lit('Coals')); [soft(box((c + s * 38, y0 - 12, z), (10, 9, h + 20), S('brick')), .8) for s in (-1, 1)]; [soft(box((c, y0 - 12, z + s * (h / 2 + 5)), (66, 9, 10), S('brick')), .8) for s in (-1, 1)]; [box((c - 27 + i * 9, y0 - 14, z), (2.4, 2.4, h + 6), S('hot')) for i in range(7)]; [strut((c - 36, y0 - 15.4, z + k * h * .3), (c + 36, y0 - 15.4, z + k * h * .3), sq(2, 3), S('hot')) for k in (-1, 1)]
    [bolt((c + sx * 48, y0 - 9, 46 + 38 * k), 'y', S('steel'), 1.8, -1) for sx in (-1, 1) for k in range(6)]; [gauge((c - 16 + 32 * k, y0 - 9, 226), -pi / 2, 9) for k in (0, 1)]
    # coal: the belt drops it into a pit, the elevator lifts it to the bunker under the roof
    px0, px1, py = -338, -222, -10
    [plate([(px0, 30), (px1, 30), (px1, 116), (px0, 116)], py + s * 58 - 1.4, py + s * 58 + 1.4, S('panel')) for s in (-1, 1)]; [strut((x, py + s * 60, 30), (x, py + s * 60, 116), sq(5, 4), S('dark'), (1, 0, 0)) for s in (-1, 1) for x in (px0 + 4, -280, px1 - 4)]; [strut((px0, py + s * 59, 117), (px1, py + s * 59, 117), sq(7, 5), S('yellow')) for s in (-1, 1)]
    box((px1, py, 74), (2.8, 116, 88), S('panel')); box((px0, py, 39), (2.8, 116, 16), S('panel')); [box((px0, py + s * 46, 80), (2.8, 24, 74), S('panel')) for s in (-1, 1)]; box((px0, py, 108), (2.8, 72, 16), S('panel')); box((px0 - 2, py, 108), (1.4, 72, 9), S('hazard')); [box((px0 + 1, py - 30 + i * 10, 84), (.8, 9.4, 32), S('rubber')) for i in range(7)]; soft(box((px0 - 8, py, 45), (18, 76, 4), S('steel')), 1); lathe((px0 - 12, py - 34, 52), [(1, 0), (4, 0), (4, 68), (1, 68)], S('steel'), 'y', 18)
    box(((px0 + px1) / 2, py, 74), (112, 112, 12), S('coal')); [soft(box((px0 + 10 + 96 * random.random(), py + random.uniform(-50, 50), 82 + random.uniform(-3, 9)), (r * 1.3, r, r), S('coal'), [random.uniform(0, 3) for _ in range(3)]), r * .22) for r in [random.uniform(7, 15) for _ in range(90)]]
    ex, ey = -254, 92; frame(ex - 34, ex + 34, ey - 38, ey + 38, F, 640, 6); box((ex, ey, 335), (60, 68, 604), S('dark')); K = [(100, ['plain']), (100, ['plain']), (100, ['plain']), (100, ['plain']), (100, ['plain']), (106, ['plain'])]
    wall('right', (ex - 34, ey - 38, F + 2), [68], K); wall('left', (ex + 34, ey + 38, F + 2), [68], K); wall('back', (ex - 34, ey + 38, F + 2), [76], [(100, ['vent:panel'])] + K[1:]); wall('front', (ex + 34, ey - 38, F + 2), [76], K)
    soft(box((ex + 2, ey, 678), (88, 92, 76), S('dark')), 3, 2); soft(box((ex + 2, ey, 718), (94, 98, 5), S('panel')), 1.2); motor((ex, ey - 46, 676), (0, -1, 0), 17, 44, 'white'); strut((ex + 34, ey, 672), (-128, ey, 626), sq(52, 44), S('panel')); soft(box((-126, ey, 617), (66, 74, 30), S('dark')), 1.6, 2)
    [strut((ex + 34, ey + s * 30, z), (bx0, ey + s * 30, z), hbeam(8, 10, 1.4), S('dark')) for s in (-1, 1) for z in (210, 400, 560)]; strut((px1 - 4, 34, 62), (ex + 4, ey - 30, 62), sq(44, 40), S('dark')); ladder(ex - 43, ey, 30, 716, pi, 'yellow'); [strut((ex - 43, ey + s * 9, z), (ex - 34, ey + s * 9, z), sq(3, 2), S('dark')) for s in (-1, 1) for z in (120, 260, 400, 540, 700)]
    # the head of the boiler: a drum of steam lying on the roof, the stack behind it, a rail round both
    [soft(box((x, 20, BT + 14), (16, 62, 22), S('dark')), 1.4) for x in (-92, 22)]; drum((-122, 20, BT + 52), 33, 178, 'steel', 'x', 64, .24); [lathe((x, 20, BT + 52), [(33, -2.4), (33.8, -2.4), (33.8, 2.4), (33, 2.4)], S('dark'), 'x', 56) for x in (-92, 22)]; [(lathe((x, 20, BT + 82), [(5, 0), (5, 14), (7, 14), (7, 18), (3, 26)], S('white'), 'z', 20)) for x in (-52, -30)]
    lathe((-20, 136, BT + 4), [(42, 0), (42, 8), (30, 30)], S('dark'), 'z', 56); lathe((-20, 136, BT + 30), [(27, 0), (27, 178), (24, 178), (24, 160)], S('tint'), 'z', 64); [lathe((-20, 136, z), [(27, 0), (29, 0), (29, 5), (27, 5)], S('dark'), 'z', 56) for z in (BT + 30, BT + 92, BT + 150, BT + 200)]; [tube([(-20 + 28 * cos(a), 136 + 28 * sin(a), BT + 152), (-20 + 60 * cos(a), 136 + 44 * sin(a), BT + 4)], .9, S('zinc'), 6) for a in (.7, 2.4, 3.9, 5.5)]
    rail([(bx0 + 6, y0 + 6), (bx1 - 6, y0 + 6), (bx1 - 6, y1 - 6), (bx0 + 6, y1 - 6), (bx0 + 6, 142)], BT + 4, 100, 'dark'); rail([(bx0 + 6, 44), (bx0 + 6, y0 + 6)], BT + 4, 100, 'dark'); ladder(40, y1 + 9, 6, BT + 100, pi / 2, 'dark'); [strut((40 + s * 9, y1 + 9, z), (40 + s * 9, y1 - 7 if z > BT else y1, z), sq(3, 1.4), S('dark')) for s in (-1, 1) for z in (120, 300, 480, BT + 102)]
    # the hall: an open bay, in it the turbine and what it drives, on one line
    house(hx0, hx1, y0, y1, HT, False); roof(hx0, hx1, y0, y1, HT, 2); A, B = 92, 318; box(((A + B) / 2, 158, 158), (B - A, 6, 248), S('white')); box((204, 62, HT - 7), (232, 236, 6), S('dark')); box((204, 50, F + 1), (232, 216, 2), S('zinc')); [soft(box((x, y0 + 8, 158), (12, 18, 254), S('dark')), 1.) for x in (A - 6, B + 6)]
    wall('right', (hx0, y0 - 9, 236), [130, 130], [(52, ['plain', 'plain'])]); soft(box((204, y0 + 2, 262), (252, 18, 50), S('dark')), 1.); wall('left', (hx1, y1, F + 2), [130, 130], [(150, ['door', 'door']), (106, ['vent', 'vent'])]); wall('front', (hx1, y0, F + 2), [125, 125], [(150, ['door', 'door']), (106, ['vent', 'plain'])]); box((hx1 - 4, 65, 160), (2.4, 240, 250), S('ink'))
    ty, tz = 34, 124; [strut((100, ty + s * 34, 42), (312, ty + s * 34, 42), hbeam(16, 22, 2.4), S('dark')) for s in (-1, 1)]; [soft(box((x, ty, 72), (22, 84, 40), S('dark')), 2, 2) for x in (112, 178, 222, 298)]
    lathe((106, ty, tz), [(14, 0), (30, 2), (33, 6), (33, 16), (38, 18), (46, 40), (54, 58), (54, 64), (44, 70), (14, 72)], S('panel'), 'x', 72); [lathe((106 + x, ty, tz), [(r, 0), (r + 4, 0), (r + 4, 4), (r, 4)], S('steel'), 'x', 72) for x, r in ((12, 32), (54, 51))]; ring((164, ty, tz), 'x', 53, 28, b=1.3); box((142, ty, tz), (74, 112, 5), S('steel')); [bolt((x, ty + s * 53, tz + 2.6), 'z', S('zinc'), 1.6) for s in (-1, 1) for x in range(112, 178, 11)]
    G('Body'); lathe((179, ty, tz), [(9, 0), (9, 5), (27, 5), (29, 7), (29, 19), (27, 21), (9, 21), (9, 38)], S('steel'), 'x', 56); [box((192, ty + 25 * cos(a), tz + 25 * sin(a)), (14.6, 5, 3), S('yellow' if i % 6 == 0 else 'dark'), (a, 0, 0)) for i, a in enumerate([2 * pi * k / 12 for k in range(12)])]; G('Wheel', (192, ty, tz))
    lathe((216, ty, tz), [(16, 0), (40, 2), (44, 6), (44, 82), (40, 88), (14, 89)], S('white'), 'x', 64); [box((258, ty + 45 * cos(a), tz + 45 * sin(a)), (66, 4, 1.8), S('white'), (a, 0, 0)) for a in [2 * pi * i / 40 for i in range(40)]]; soft(box((258, ty, tz + 52), (48, 56, 20), S('white')), 2, 2); sign((258, ty - 28.4, tz + 52), -pi / 2, 13); tag((234, ty - 28.4, tz + 52), -pi / 2, 14, 9)
    [strut((A + 8, y0 - 1, z), (B - 8, y0 - 1, z), sq(3.4, 2.4), S('yellow')) for z in (84, 128)]; [strut((x, y0 - 1, F), (x, y0 - 1, 129), sq(3.4), S('yellow'), (1, 0, 0)) for x in (160, 250)]; [box((204, y, HT - 12), (190, 13, 3), lit('Tube')) for y in (-40, 40, 110)]
    # steam from the drum, down the front of the boiler house into the turbine; what is left of it goes to the cooler under the fan
    pipe([(4, 20, BT + 84), (4, 20, BT + 118), (104, 20, BT + 118), (104, 20, HT + 40), (130, 20, HT + 40), (130, 20, 176)], 12, 'steel', 24, 28, True); wheel((104, -8, 440), (0, -1, 0), 15, 'yellow'); lathe((104, 20, 424), [(18, 0), (18, 32)], S('dark'), 'z', 32); lathe((104, 5, 440), [(9, 0), (9, -12)], S('dark'), 'y', 20); [strut((104, 20, z), (bx1, 20, z), sq(8, 6), S('dark')) for z in (340, 520)]; lathe((130, 20, HT + 4.8), [(18, 0), (18, 3)], S('dark'), 'z', 32)
    fan((244, 90, HT + 5), 62, 'Fan'); rail([(146, -52), (326, -52), (326, 182), (92, 182)], HT + 4, 100, 'dark')
    # where one walks, and what one reads there
    deck(-150, 334, gate=(246, 334)); desk((18, y0 - 2.9, 190), 'right', 84, 50, 1); stop((64, y0 - 2.8, 160), -pi / 2); tag((18, y0 - 2.9, 142), -pi / 2, 20, 13); title('02', (-94, y0 - 3.4, 306), 'right', 44); title('75', (hx1 + 3.4, 128, 146), 'front', 34); sign((hx1 + 3.2, 0, 142), 0, 22); sign((ex, ey - 41.2, 182), -pi / 2, 22, 'mind')
    strip((A - 8, y0 - 12.2, 238), (B + 8, y0 - 12.2, 238), 'right', 'LedGreen', 2.4); strip((bx0 + 5, y0 - 3.6, 262), (bx0 + 5, y0 - 3.6, 588), 'right', 'LedGreen', 2.4); [shade((hx1 + 3, y, 186), 'front') for y in (2, 128)]; [shade((x, y1 + 3, 254), 'left') for x in (-94, 18)]; shade((c, y0 - 3, 254), 'right', 70)
    [eye((x, y, BT + 4.8)) for x in (bx0 + 20, bx1 - 20) for y in (y0 + 22, y1 - 22)]; socket(0); beacon((326, -52, HT + 106), 4); beacon((bx1 - 6, y0 + 6, BT + 106), 4)
    # ash: a skip under a chute, half full
    [plate([(-218, 34), (-164, 34), (-156, 92), (-226, 92)], y, y + 2, S('panel')) for y in (-170, -92)]; [strut((x, -170, 34 if s < 0 else 92), (x, -90, 34 if s < 0 else 92), sq(5, 4), S('dark')) for x, s in ((-218, -1), (-164, -1), (-226, 1), (-156, 1))]; box((-222, -130, 63), (2, 78, 58), S('panel'), (0, -.137, 0)); box((-160, -130, 63), (2, 78, 58), S('panel'), (0, .137, 0)); box((-191, -130, 36), (54, 78, 3), S('panel')); box((-191, -130, 78), (62, 76, 4), S('coal')); [box((x, -130, 30), (8, 86, 8), S('dark')) for x in (-210, -172)]
    lights(Ready=('LedGreen', 'Panel1'), Run=('Tube', 'Coals'), Beacon=('Amber',))

if __name__ == '__main__': bigworks.go()
