"""The other power stations as large works of the same family as modern.py's FuelGenBig.
  blender -b -P Art/blender/bigpower.py [-- names]       WW_QUICK=1: a look only
Same ground rules: covers of black metallic, gunmetal, a flat black frame, yellow where hands and feet must take care; what turns or lights up in the game is a model of its own (bigworks.APART)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from modern import *
import bigworks
modern_wall = wall
pieces.clear(); F = 30
import yard; yard_fusion = yard.pieces['Fusion'][0]; pieces.clear()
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
def shade(at, face): q = len(parts); soft(box((5, 0, 1), (10, 46, 7), S('dark')), .8, 2); box((10.2, 0, .6), (.8, 40, 2.8), lit('Tube')); set_down(q, at, FACE[face])   # a lamp over a door: one kind everywhere, its glass to the front
def wall(face, at, cols, rows): # behind, where no sun comes, two doors side by side are never quite of the same dark
    if face in ('left', 'back'):
        for r in [r for _, r in rows]:
            for i, k in enumerate(r):
                if k == 'door': r[i] = 'door:paint2' if i == 0 or r[i - 1] != 'door:paint2' else 'door:paint3'
    modern_wall(face, at, cols, rows)
def pit(px0, px1, py, what, grain=(7, 15), n=90): # the belt drops its load into an open bin
    [plate([(px0, 30), (px1, 30), (px1, 116), (px0, 116)], py + s * 58 - 1.4, py + s * 58 + 1.4, S('panel')) for s in (-1, 1)]; [strut((x, py + s * 60, 30), (x, py + s * 60, 116), sq(5, 4), S('dark'), (1, 0, 0)) for s in (-1, 1) for x in (px0 + 4, (px0 + px1) / 2, px1 - 4)]; [strut((px0, py + s * 59, 117), (px1, py + s * 59, 117), sq(7, 5), S('yellow')) for s in (-1, 1)]
    box((px1, py, 74), (2.8, 116, 88), S('panel')); box((px0, py, 39), (2.8, 116, 16), S('panel')); [box((px0, py + s * 46, 80), (2.8, 24, 74), S('panel')) for s in (-1, 1)]; box((px0, py, 108), (2.8, 72, 16), S('panel')); box((px0 - 2, py, 108), (1.4, 72, 9), S('hazard')); [box((px0 + 1, py - 30 + i * 10, 84), (.8, 9.4, 32), S('rubber')) for i in range(7)]; soft(box((px0 - 8, py, 45), (18, 76, 4), S('steel')), 1); lathe((px0 - 12, py - 34, 52), [(1, 0), (4, 0), (4, 68), (1, 68)], S('steel'), 'y', 18)
    box(((px0 + px1) / 2, py, 74), (px1 - px0 - 4, 112, 12), S(what)); [soft(box((px0 + 10 + (px1 - px0 - 20) * random.random(), py + random.uniform(-50, 50), 82 + random.uniform(-3, 9)), (r * 1.3, r, r), S(what), [random.uniform(0, 3) for _ in range(3)]), r * .22) for r in [random.uniform(*grain) for _ in range(n)]]
def hatch(x0, x1, y): # a closed way in for a belt: a hood 72 cm wide, open from z 47 to 100, a curtain, a roller before it
    [soft(box(((x0 + x1) / 2, y + s * 38, 73), (x1 - x0, 3, 86), S('panel')), .5) for s in (-1, 1)]; soft(box(((x0 + x1) / 2, y, 117), (x1 - x0 + 4, 82, 4), S('panel')), .8); box(((x0 + x1) / 2, y, 37), (x1 - x0, 74, 14), S('dark')); box((x1 - 1, y, 73), (3, 74, 86), S('ink')); soft(box((x0 + 1, y, 108), (3, 74, 15), S('panel')), .4); box((x0 - 1, y, 108), (1.2, 70, 8), S('hazard')); [box((x0 + 4, y - 30 + i * 10, 84), (.8, 9.4, 32), S('rubber')) for i in range(7)]
    soft(box((x0 - 6, y, 44.6), (20, 72, 3.6), S('steel')), .8); lathe((x0 - 10, y - 34, 52), [(1, 0), (4, 0), (4, 68), (1, 68)], S('steel'), 'y', 18)
def duct(pts, r, bands): # a wide insulated pipe with straps: bright steel before the dark sheets
    pipe(pts, r, 'steel', r * 1.5, 36, False)
    for at, axis in bands: lathe(at, [(r, -2.4), (r + .8, -2.4), (r + .8, 2.4), (r, 2.4)], S('dark'), axis, 44)
# every door must swing free by a quarter turn: no ladder, tank, pipe or post before it
bigworks.APART['CoalGenBig'] = dict(Fan='CoalGenFan', Wheel='CoalGenWheel', Beacon='CoalGenBeacon', Ready='CoalGenReady', Run='CoalGenRun')

# ---- burning coal: a boiler house with its elevator and stack, a hall for the turbine; 7 m long, 4 m wide, 8 m high
@piece('CoalGenBig', 4096)
def f():
    ground(340, -196, 196, deep=110); y0, y1 = -60, 190; bx0, bx1, BT = -150, 74, 600; hx0, hx1, HT = 74, 334, 290
    # the boiler house: tall, closed, its fire door on the side one walks along
    house(bx0, bx1, y0, y1, BT); roof(bx0, bx1, y0, y1, BT, 2)
    wall('right', (bx0, y0, F + 2), [112, 112], [(218, ['', 'plain:panel']), (116, ['plain', 'plain']), (116, ['vent', 'plain']), (116, ['plain', 'plain'])])
    wall('left', (bx1, y1, F + 2), [112, 112], [(218, ['plain', 'door']), (116, ['vent', 'plain']), (116, ['plain', 'vent']), (116, ['plain', 'plain'])])
    wall('back', (bx0, y1, F + 2), [125, 125], [(218, ['plain', 'plain']), (116, ['plain', 'plain']), (116, ['plain', 'plain']), (116, ['vent', 'vent'])])
    wall('front', (bx1, y0, 292), [125, 125], [(74, ['plain', 'plain']), (116, ['plain', 'vent']), (116, ['plain', 'plain'])])
    # the fire: a front of cast iron, brick round the mouth, a door ajar behind bars
    c = -94; soft(box((c, y0 - 3, 141), (106, 12, 214), S('cast')), 1.6, 2)
    for z, h in ((170, 56), (92, 34)):
        box((c, y0 - 9.2, z), (66, 1, h), lit('Coals')); [soft(box((c + s * 38, y0 - 12, z), (10, 9, h + 20), S('cast')), .8) for s in (-1, 1)]; [soft(box((c, y0 - 12, z + s * (h / 2 + 5)), (66, 9, 10), S('cast')), .8) for s in (-1, 1)]; [box((c - 27 + i * 9, y0 - 14, z), (3.6, 2.6, h + 6), S('cast')) for i in range(7)]; [strut((c - 36, y0 - 15.4, z + k * h * .3), (c + 36, y0 - 15.4, z + k * h * .3), sq(2.4, 4), S('cast')) for k in (-1, 1)]
        [lathe((c - 45, y0 - 13, z + k * h * .3 - 5), [(3, 0), (3, 10)], S('steel'), 'z', 18) for k in (-1, 1)]; [box((c + 38, y0 - 19, z + k * 8), (2.4, 6, 2.4), S('steel')) for k in (-1, 1)]; soft(strut((c + 38, y0 - 22, z - 12), (c + 38, y0 - 22, z + 12), sq(3, 2.6), S('steel'), (1, 0, 0)), .6)   # hinges on the left, a grip on the right
    [bolt((c + sx * 48, y0 - 9, 46 + 38 * k), 'y', S('steel'), 1.8, -1) for sx in (-1, 1) for k in range(6)]; [gauge((c - 16 + 32 * k, y0 - 9, 226), -pi / 2, 9) for k in (0, 1)]
    # coal: the belt drops it into a pit, the elevator lifts it to the bunker under the roof
    px0, px1, py = -338, -222, -10; pit(px0, px1, py, 'coal')
    ex, ey = -254, 92; frame(ex - 34, ex + 34, ey - 38, ey + 38, F, 640, 6); box((ex, ey, 335), (60, 68, 604), S('dark')); K = [(100, ['plain']), (100, ['plain']), (100, ['plain']), (100, ['plain']), (100, ['plain']), (106, ['plain'])]
    wall('right', (ex - 34, ey - 38, F + 2), [68], K); wall('left', (ex + 34, ey + 38, F + 2), [68], K); wall('back', (ex - 34, ey + 38, F + 2), [76], [(100, ['vent:panel'])] + K[1:]); wall('front', (ex + 34, ey - 38, F + 2), [76], K)
    soft(box((ex + 2, ey, 678), (88, 92, 76), S('dark')), 3, 2); soft(box((ex + 2, ey, 718), (94, 98, 5), S('panel')), 1.2); motor((ex, ey - 46, 676), (0, -1, 0), 17, 44, 'white'); strut((ex + 34, ey, 672), (-128, ey, 626), sq(52, 44), S('panel')); soft(box((-126, ey, 617), (66, 74, 30), S('dark')), 1.6, 2)
    [strut((ex + 34, ey + s * 30, z), (bx0, ey + s * 30, z), hbeam(8, 10, 1.4), S('dark')) for s in (-1, 1) for z in (210, 400, 560)]; strut((px1 - 4, 34, 62), (ex + 4, ey - 30, 62), sq(44, 40), S('dark')); ladder(ex - 43, ey + 16, 30, 716, pi, 'yellow'); [strut((ex - 43, ey + 16 + s * 9, z), (ex - 34, ey + 16 + s * 9, z), sq(3, 2), S('dark')) for s in (-1, 1) for z in (120, 260, 400, 540, 700)]
    duct([(-94, 184, 300), (-94, 226, 300), (-94, 226, 548), (-94, 184, 548)], 25, [((-94, 226, z), 'z') for z in (350, 425, 500)]); [box((-94, 212, z), (20, 44, 6), S('dark')) for z in (350, 500)]; duct([(18, 184, 420), (18, 216, 420), (18, 216, 520), (18, 184, 520)], 14, [((18, 216, 470), 'z')])
    # water, straight through the elevator's foot into the boiler; filters by a belt of their own, a chute takes them in
    port((-346, 75, 62), (-1, 0, 0), 14, 8, 'steel'); pipe([(-332, 75, 62), (bx0, 75, 62)], 6.4, 'steel', 10, 20, False); [lathe((x, 75, 62), [(6.4, 0), (11, 0), (11, 3), (6.4, 3)], S('dark'), 'x', 28) for x in (ex - 37, ex + 34, bx0 - 3)]; lathe((-318, 75, 62), [(6.4, -8), (10, -8), (10, 8), (6.4, 8)], S('dark'), 'x', 28); lathe((-318, 75, 72), [(1.6, 0), (1.6, 10)], S('steel'), 'z', 12); wheel((-318, 75, 82), (0, 0, 1), 8, 'yellow')
    hatch(-338, -288, 160); soft(box((-218, 166, 70), (142, 46, 48), S('dark')), 1.2); [box((x, 166, 70), (4, 49, 51), S('panel')) for x in (-262, -206)]; [strut((x, 166, 26), (x, 166, 48), sq(8), S('dark'), (1, 0, 0)) for x in (-262, -206)]
    # the head of the boiler: a drum of steam lying on the roof, the stack behind it, a rail round both
    [soft(box((x, 20, BT + 14), (16, 62, 22), S('dark')), 1.4) for x in (-92, 22)]; drum((-122, 20, BT + 52), 33, 178, 'steel', 'x', 64, .24); [lathe((x, 20, BT + 52), [(33, -2.4), (33.8, -2.4), (33.8, 2.4), (33, 2.4)], S('dark'), 'x', 56) for x in (-92, 22)]; [(lathe((x, 20, BT + 82), [(5, 0), (5, 14), (7, 14), (7, 18), (3, 26)], S('white'), 'z', 20)) for x in (-52, -30)]
    lathe((-20, 136, BT + 4), [(42, 0), (42, 8), (30, 30)], S('dark'), 'z', 56); lathe((-20, 136, BT + 30), [(27, 0), (27, 178), (24, 178), (24, 160)], S('tint'), 'z', 64); [lathe((-20, 136, z), [(27, 0), (29, 0), (29, 5), (27, 5)], S('dark'), 'z', 56) for z in (BT + 30, BT + 92, BT + 150, BT + 200)]; [tube([(-20 + 28 * cos(a), 136 + 28 * sin(a), BT + 152), (-20 + 60 * cos(a), 136 + 44 * sin(a), BT + 4)], .9, S('zinc'), 6) for a in (.7, 2.4, 3.9, 5.5)]
    rail([(bx0 + 6, y0 + 6), (bx1 - 6, y0 + 6), (bx1 - 6, y1 - 6), (bx0 + 6, y1 - 6), (bx0 + 6, 142)], BT + 4, 100, 'dark'); rail([(bx0 + 6, 44), (bx0 + 6, y0 + 6)], BT + 4, 100, 'dark'); ladder(40, y1 + 9, 6, BT + 100, pi / 2, 'dark'); [strut((40 + s * 9, y1 + 9, z), (40 + s * 9, y1 - 7 if z > BT else y1, z), sq(3, 1.4), S('dark')) for s in (-1, 1) for z in (120, 300, 480, BT + 102)]
    # the hall: an open bay, in it the turbine and what it drives, on one line
    house(hx0, hx1, y0, y1, HT, False); roof(hx0, hx1, y0, y1, HT, 2); A, B = 92, 318; box(((hx0 + hx1) / 2, 158, 158), (hx1 - hx0 - 10, 6, 248), S('white')); box((204, 62, HT - 7), (232, 236, 6), S('dark')); box((204, 50, F + 1), (232, 216, 2), S('zinc')); [soft(box((x, y0 + 8, 158), (12, 18, 254), S('dark')), 1.) for x in (A - 6, B + 6)]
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
    deck(-150, 334, gate=(246, 334)); desk((18, y0 - 2.9, 190), 'right', 84, 50, 1); stop((64, y0 - 2.8, 160), -pi / 2); plate_((18, y0 - 2.9, 142), 'right', 20, 13, ('WILDWORKS', '02'), ('STEAM TURBINE', ''), ('75 kW', '400 V'), ('50 Hz', 'No 02-0075')); title('02', (-94, y0 - 3.4, 306), 'right', 44); title('75', (hx1 + 3.4, 128, 146), 'front', 34); sign((hx1 + 3.2, 0, 142), 0, 22); sign((ex, ey - 41.2, 182), -pi / 2, 22, 'mind')
    strip((A - 8, y0 - 12.2, 238), (B + 8, y0 - 12.2, 238), 'right', 'LedGreen', 2.4); strip((bx0 + 5, y0 - 3.6, 262), (bx0 + 5, y0 - 3.6, 588), 'right', 'LedGreen', 2.4); [shade((hx1 + 3, y, 186), 'front') for y in (2, 128)]; shade((-94, y1 + 3, 254), 'left'); shade((c, y0 - 3, 254), 'right')
    [eye((x, y, BT + 4.8)) for x in (bx0 + 20, bx1 - 20) for y in (y0 + 22, y1 - 22)]; socket(0); beacon((326, -52, HT + 106), 4); beacon((bx1 - 6, y0 + 6, BT + 106), 4)
    # ash: a skip under a chute, half full; it, the pit and the elevator stand on one floor of plate
    box((-244, 6, 24), (184, 366, 4), S('blue2')); [strut((x, -178, 13), (x, 178, 13), hbeam(12, 20, 1.6), S('dark')) for x in (-226, -158)]
    [plate([(-218, 34), (-164, 34), (-156, 92), (-226, 92)], y, y + 2, S('panel')) for y in (-170, -92)]; [strut((x, -170, 34 if s < 0 else 92), (x, -90, 34 if s < 0 else 92), sq(5, 4), S('dark')) for x, s in ((-218, -1), (-164, -1), (-226, 1), (-156, 1))]; box((-222, -130, 63), (2, 78, 58), S('panel'), (0, -.137, 0)); box((-160, -130, 63), (2, 78, 58), S('panel'), (0, .137, 0)); box((-191, -130, 36), (54, 78, 3), S('panel')); box((-191, -130, 78), (62, 76, 4), S('coal')); [box((x, -130, 30), (8, 86, 8), S('dark')) for x in (-210, -172)]
    lights(Ready=('LedGreen', 'Panel1'), Run=('Tube', 'Coals'), Beacon=('Amber',))

# ---- burning what rots: a digester as wide as a house, a hall for the engine that lives on its gas; 8 m long, 4 m wide, 6 m high
bigworks.APART['BioGenBig'] = dict(Fan='BioGenFan', Wheel='BioGenWheel', Beacon='BioGenBeacon', Ready='BioGenReady', Run='BioGenRun')
@piece('BioGenBig', 4096)
def f():
    ground(400, -196, 196); c, R = -128, 172; y0, y1 = -60, 190; hx0, hx1, HT = 76, 392, 300
    # the digester: staves of sheet between hoops, a cone of steel on it, a hatch, a glass, a ladder
    lathe((c, 8, 26), [(R - 4, 0), (R + 7, 0), (R + 7, 10), (R, 12)], S('dark'), 'z', 96); lathe((c, 8, 38), [(R - 2, 0), (R - 2, 342)], S('ink'), 'z', 96)
    n = 20
    for k, (z, h) in enumerate(((38, 112), (152, 112), (266, 112))):
        for i in range(n):
            a = 2 * pi * (i + .5) / n; q = len(parts); w = 2 * pi * R / n - 1.4; m = random.choice(('paint', 'paint', 'paint2', 'paint3')); mesh([((R + d) * cos(t), (R + d) * sin(t), zz) for d in (-1.2, 1.2) for t in [w / R * (j / 6 - .5) for j in range(7)] for zz in (z, z + h)], [(14 + 2 * j, 14 + 2 * j + 2, 14 + 2 * j + 3, 14 + 2 * j + 1) for j in range(6)] + [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(6)] + [(2 * j + e, 14 + 2 * j + e, 14 + 2 * j + 2 + e, 2 * j + 2 + e)[::1 if e else -1] for e in (0, 1) for j in range(6)] + [(0, 14, 15, 1), (12, 13, 27, 26)], S(m)); set_down(q, (c, 8, 0), a)
    [lathe((c, 8, z), [(R + .6, -4), (R + 3, -4), (R + 3, 4), (R + .6, 4)], S('dark'), 'z', 96) for z in (151, 265)]; [bolt((c + (R + 3) * cos(a), 8 + (R + 3) * sin(a), z), 'x' if abs(cos(a)) > .7 else 'y', S('zinc'), 1.4, 1 if (cos(a) if abs(cos(a)) > .7 else sin(a)) > 0 else -1) for z in (151, 265) for a in [2 * pi * (i + .5) / n for i in range(n)]]
    lathe((c, 8, 378), [(R + 6, 0), (R + 6, 7), (R - 2, 10), (120, 52), (60, 74), (34, 80), (34, 92)], S('steel'), 'z', 96); [strut((c + 34 * cos(a), 8 + 34 * sin(a), 460), (c + (R - 2) * cos(a), 8 + (R - 2) * sin(a), 389), sq(3, 2), S('steel')) for a in [2 * pi * i / 12 for i in range(12)]]; lathe((c, 8, 466), [(40, 0), (40, 6), (26, 12), (26, 30), (30, 30), (30, 34), (10, 38)], S('dark'), 'z', 48); motor((c, 8, 502), (0, 0, 1), 15, 40, 'white')
    top = [(c + (R - 4) * cos(a), 8 + (R - 4) * sin(a)) for a in [-.25 + (2 * pi - .55) * i / 16 for i in range(17)]]; rail(top, 384, 100, 'dark'); ladder(c - R - 9, 8, 30, 484, pi, 'yellow'); [strut((c - R - 9, 8 + s * 9, z), (c - R + 2, 8 + s * 9, z), sq(3, 2), S('dark')) for s in (-1, 1) for z in (90, 210, 330)]
    q = len(parts); lathe((R - 2, 0, 196), [(44, 0), (44, 8), (40, 9)], S('dark'), 'x', 56); lathe((R + 6, 0, 196), [(46, 0), (46, 6), (35, 6), (33, 7), (26, 11), (12, 13), (0, 13.4)], S('paint2'), 'x', 56); ring((R + 12, 0, 196), 'x', 40.5, 20, b=1.9); lathe((R + 19, 0, 196), [(5, 0), (5, 5), (3, 7)], S('dark'), 'x', 24); wheel((R + 27, 0, 196), (1, 0, 0), 12, 'dark'); [soft(box((R + 12, 40, 196 + k * 20), (6, 26, 6), S('dark')), .8) for k in (-1, 1)]; lathe((R + 12, 53, 168), [(3.2, 0), (3.2, 56)], S('steel'), 'z', 20); set_down(q, (c, 8, 0), 2.15)   # the hatch
    q = len(parts); soft(box((R + 2, 0, 196), (6, 17, 150), S('dark')), 1.4); box((R + 5.2, 0, 196), (.6, 8, 134), lit('Level')); set_down(q, (c, 8, 0), -1.38)
    # what it is fed with: chips in a bin, a screw that lifts them in through the side
    pit(-398, -306, -118, 'wood', (4, 11), 110); a, b = Vector((-330, -118, 62)), Vector((-216, -92, 236)); strut(a, b, [(17 * cos(t), 17 * sin(t)) for t in [2 * pi * i / 28 for i in range(28)]], S('steel')); [strut(a.lerp(b, k), a.lerp(b, k + .03), [(20 * cos(t), 20 * sin(t)) for t in [2 * pi * i / 28 for i in range(28)]], S('dark')) for k in (.2, .5, .8)]; motor(tuple(a.lerp(b, -.04)), tuple((a - b).normalized()), 13, 30, 'white'); strut((-262, -103, 28), (-262, -103, 158), sq(8), S('dark'), (1, 0, 0))
    # the gas: off the top, through a drier, into the hall
    duct([(c + 60, 60, 440), (c + 60, 60, 520), (120, 60, 520), (120, 60, HT + 2)], 11, [((120, 60, 420), 'z'), ((0, 60, 520), 'x')]); wheel((120, 34, 380), (0, -1, 0), 13, 'yellow'); lathe((120, 60, 364), [(17, 0), (17, 32)], S('dark'), 'z', 32); lathe((120, 45, 380), [(8, 0), (8, -10)], S('dark'), 'y', 20)
    # the hall, its bay open: an engine of four, the wheel, what makes the current
    house(hx0, hx1, y0, y1, HT, False); roof(hx0, hx1, y0, y1, HT, 3); A, B = 98, 330; box(((hx0 + hx1) / 2, 158, 163), (hx1 - hx0 - 10, 6, 258), S('white')); box((234, 62, HT - 7), (300, 236, 6), S('dark')); box((234, 50, F + 1), (300, 216, 2), S('zinc')); [soft(box((x, y0 + 8, 163), (12, 18, 264), S('dark')), 1.) for x in (A - 6, B + 6)]
    wall('right', (hx0, y0 - 9, 246), [127, 127], [(52, ['plain', 'plain'])]); soft(box((203, y0 + 2, 272), (250, 18, 50), S('dark')), 1.); wall('right', (B, y0, F + 2), [62], [(214, ['plain']), (52, ['vent'])]); wall('left', (hx1, y1, F + 2), [105, 105, 106], [(166, ['door', 'door', 'door']), (100, ['vent', 'plain', 'vent'])]); wall('front', (hx1, y0, F + 2), [125, 125], [(166, ['door', 'door']), (100, ['vent', 'vent'])]); wall('back', (hx0, y1, F + 2), [125, 125], [(266, ['plain', 'plain'])]); box((hx1 - 4, 65, 165), (2.4, 240, 262), S('ink'))
    ey = 26; [strut((112, ey + s * 30, 42), (322, ey + s * 30, 42), hbeam(14, 22, 2.2), S('dark')) for s in (-1, 1)]; soft(box((162, ey, 88), (96, 60, 66), S('panel')), 3, 2); soft(box((162, ey, 60), (88, 66, 14), S('engine')), 2)
    for i in range(4): x = 127 + i * 23.4; soft(box((x, ey, 136), (20.4, 46, 32), S('panel')), 2, 2); [box((x, ey, 126 + k * 5), (21.8, 48, 1.4), S('engine')) for k in range(5)]; soft(box((x, ey, 157), (19, 36, 12), S('engine')), 2.4, 2); [bolt((x, ey + y, 163), 'z', S('zinc'), 1.3) for y in (-11, 11)]; tube([(x, ey - 22, 146), (x, ey - 38, 146), (x, ey - 42, 154)], 4.6, S('tint'), 18); tube([(x, ey + 22, 146), (x, ey + 40, 146)], 4.6, S('steel'), 16)
    drum((114, ey - 42, 160), 7.4, 98, 'tint', 'x', 28); drum((114, ey + 42, 146), 7.4, 98, 'steel', 'x', 28); duct([(204, ey - 42, 160), (222, ey - 42, 160), (222, ey - 42, 214), (222, 120, 214), (222, 120, HT + 6)], 8, []); [gauge((140 + 20 * k, ey - 30.4, 98), -pi / 2, 6) for k in range(3)]
    G('Body'); lathe((214, ey, 92), [(8, 0), (38, 1), (38, 12), (36, 13), (8, 13)], S('steel'), 'x', 64); [box((220.6, ey + 38 * cos(t), 92 + 38 * sin(t)), (9, 4, 2.6), S('yellow' if i % 8 == 0 else 'dark'), (t, 0, 0)) for i, t in enumerate([2 * pi * k / 24 for k in range(24)])]; G('Wheel', (220, ey, 92))
    lathe((210, ey, 92), [(12, 0), (12, 34)], S('dark'), 'x', 28); lathe((238, ey, 92), [(16, 0), (34, 2), (37, 6), (37, 66), (34, 72), (12, 73)], S('white'), 'x', 60); [box((274, ey + 38 * cos(t), 92 + 38 * sin(t)), (54, 3.4, 1.6), S('white'), (t, 0, 0)) for t in [2 * pi * i / 36 for i in range(36)]]; soft(box((274, ey, 136), (44, 48, 18), S('white')), 2, 2); sign((274, ey - 24.4, 136), -pi / 2, 12); soft(box((274, ey, 54), (60, 70, 16), S('dark')), 2)
    [strut((A + 4, y0 - 1, z), (B - 4, y0 - 1, z), sq(3.4, 2.4), S('yellow')) for z in (84, 128)]; [strut((x, y0 - 1, F), (x, y0 - 1, 129), sq(3.4), S('yellow'), (1, 0, 0)) for x in (170, 252)]; [box((214, y, HT - 12), (200, 13, 3), lit('Tube')) for y in (-40, 40, 110)]
    # its own stack, the silencer lying on the roof, the cooler
    [strut((x, 120, HT + 4), (x, 120, HT + 20), hbeam(44, 14, 2), S('dark'), (1, 0, 0)) for x in (240, 316)]; drum((206, 120, HT + 42), 25, 142, 'steel', 'x', 56); [lathe((x, 120, HT + 42), [(25.4, -2.4), (25.4, 2.4)], S('dark'), 'x', 40) for x in (240, 316)]; pipe([(346, 120, HT + 42), (366, 120, HT + 42), (366, 120, 440)], 10, 'tint', 18, 26, False); lathe((366, 120, 428), [(11.4, 0), (11.4, 3)], S('dark'), 'z', 28); lathe((366, 120, 440), [(10, 0), (7, 0), (7, -30)], S('ink'), 'z', 28); lathe((222, 120, HT + 4.8), [(13, 0), (13, 3)], S('dark'), 'z', 28); fan((296, 6, HT + 5), 48, 'Fan'); rail([(hx0 + 6, y0 + 6), (hx1 - 6, y0 + 6), (hx1 - 6, y1 - 6), (hx0 + 6, y1 - 6)], HT + 4, 100, 'dark')
    deck(76, 392, gate=(304, 392)); q = len(parts); soft(box((R + 5, 0, 176), (9, 84, 60), S('dark')), 1.4); set_down(q, (c, 8, 0), -.62)
    desk((361, y0 - 2.9, 182), 'right', 56, 40, 1); stop((361, y0 - 2.8, 142), -pi / 2); q = len(parts); [soft(box((R + 10.4, 0, 176), (2, 70, 46), S('panel')), .8), sign((R + 11.6, 0, 176), 0, 26, 'mind')]; set_down(q, (c, 8, 0), -.62)
    q = len(parts); title('04', (R + 2.6, 0, 322), 'front', 58); set_down(q, (c, 8, 0), -pi / 2 + .02); title('30', (hx1 + 3.4, 128, 150), 'front', 34); sign((hx1 + 3.2, 0, 150), 0, 22)
    strip((A - 8, y0 - 12.2, 248), (B + 4, y0 - 12.2, 248), 'right', 'LedGreen', 2.4); lathe((c, 8, 372), [(R + 1.5, 0), (R + 3.4, 0), (R + 3.4, 2.6), (R + 1.5, 2.6)], lit('LedGreen'), 'z', 96); [shade((hx1 + 3, y, 202), 'front') for y in (2, 128)]; [shade((x, y1 + 3, 202), 'left') for x in (128, 234, 340)]
    [eye((x, y, HT + 4.8)) for x in (hx0 + 20, hx1 - 20) for y in (y0 + 22, y1 - 22)]; socket(40); beacon((hx1 - 6, y0 + 6, HT + 106), 4)
    lights(Ready=('LedGreen', 'Panel1'), Run=('Tube',), Beacon=('Amber',))

# ---- the star in a ring: the torus of yard.py's Fusion, three metres wide now, in an open court between two wings; 9 m long, 6 m wide, 6 m high
bigworks.APART['FusionBig'] = dict(Fan='FusionFan', Beacon='FusionBeacon', Ready='FusionReady', Run='FusionRun')
@piece('FusionBig', 4096)
def f():
    ground(440, -300, 300, deep=110); K = 2.15; X = 208; T, PZ = 390, 486; yb = 214
    keep = list(parts); parts.clear(); yard_fusion(); bpy.context.view_layer.update(); core = [o for o in parts if all((v.co.x ** 2 + v.co.y ** 2) ** .5 < .765 and .13 < v.co.z < 1.985 for v in o.data.vertices) and 'black' not in o.data.materials[0].name and not (max(o.dimensions) < .12 and (min(v.co.z for v in o.data.vertices) > 1.7 or max(v.co.z for v in o.data.vertices) < .34))]; [bpy.data.objects.remove(o) for o in parts if o not in core]; m = Matrix.Translation((0, 0, .04)) @ Matrix.Scale(K, 4); [o.data.transform(m) for o in core]; parts[:] = keep + core
    lathe((0, 0, 26), [(196, 0), (196, 8), (186, 10), (120, 10)], S('concrete'), 'z', 96); lathe((0, 0, 34), [(178, 0), (186, 0), (186, 3), (178, 3)], S('yellow'), 'z', 96); lathe((0, 0, 34), [(175, 0), (175, 3.8), (120, 3.8)], S('concrete'), 'z', 96)
    # two wings and a wall behind: pumps and cold on the left, the current on the right
    house(-436, -X, -110, 294, T); roof(-436, -X, -110, 294, T, 2); house(X, 436, -110, 294, T); roof(X, 436, -110, 294, T, 2); house(-X, X, yb, 294, PZ - 10); roof(-X, X, yb, 294, PZ - 10, 3)
    for x0 in (-436, X): wall('right', (x0, -110, F + 2), [114, 114], [(214, ['plain', 'plain:panel'] if x0 < 0 else ['plain:panel', 'door']), (142, ['vent', 'plain'] if x0 < 0 else ['plain', 'vent'])]); wall('left', (x0 + 228, 294, F + 2), [114, 114], [(214, ['door', 'plain']), (142, ['vent', 'vent'])])
    wall('front', (436, -110, F + 2), [101] * 4, [(214, ['door', 'plain', 'door', 'plain']), (142, ['vent', 'plain', 'vent', 'plain'])]); wall('back', (-436, 294, F + 2), [101] * 4, [(214, ['door', 'plain', 'door', 'plain']), (142, ['plain', 'vent', 'plain', 'vent'])]); wall('front', (-X, -110, F + 2), [108] * 3, [(214, ['plain', 'plain', 'plain']), (142, ['plain', 'vent', 'plain'])]); wall('back', (X, yb, F + 2), [108] * 3, [(214, ['plain', 'plain', 'plain']), (142, ['plain', 'vent', 'plain'])])
    wall('right', (-X, yb, F + 2), [104] * 4, [(148, ['plain'] * 4), (148, ['plain'] * 4), (146, ['vent', 'plain', 'plain', 'vent'])]); wall('left', (X, 294, F + 2), [104] * 4, [(214, ['plain', 'door', 'door', 'plain']), (228, ['vent', 'plain', 'plain', 'vent'])])
    # the portal over it: two legs before, a deep beam round the court, the cables that come down to every coil
    [(soft(box((s * (X - 14), -146, (F + PZ) / 2), (30, 34, PZ - F), S('dark')), 1.6), strut((s * (X - 14), -160, PZ - 86), (s * (X - 14), -226, PZ - 6), sq(20, 16), S('dark')), box((s * (X - 14), -146, F + 2), (58, 62, 5), S('dark')), [bolt((s * (X - 14) + i * 22, -146 + j * 24, F + 4.5), 'z', S('zinc'), 2.4) for i in (-1, 1) for j in (-1, 1)]) for s in (-1, 1)]   # the legs stand back beside the wings: nothing before the ring
    frame(-X, X, -240, yb, PZ, PZ + 78, 12); box((0, -228, PZ + 39), (2 * X - 20, 16, 70), S('ink')); wall('right', (-X, -240, PZ + 2), [104] * 4, [(74, ['plain'] * 4)]); [(box((s * (X - 7), -14, PZ + 39), (8, 430, 70), S('ink')), wall('front' if s > 0 else 'back', (s * X, -238 if s > 0 else yb, PZ + 2), [113] * 4, [(74, ['plain'] * 4)])) for s in (-1, 1)]
    [strut((x, -230, PZ + 66), (x, yb, PZ + 66), hbeam(12, 20, 1.8), S('dark')) for x in (-100, 100)]; [strut((-X, y, PZ + 48), (X, y, PZ + 48), hbeam(10, 14, 1.6), S('dark')) for y in (-90, 90)]; lathe((0, 0, PZ - 30), [(56, 0), (62, 4), (62, 40), (40, 46), (40, 74)], S('dark'), 'z', 64); lathe((0, 0, 424), [(30, 0), (30, 40)], S('steel'), 'z', 48)
    for i in range(12): a = i * pi / 6 + pi / 12; u, w = cos(a), sin(a); hose([(u * 58, w * 58, PZ - 14), (u * 92, w * 92, PZ - 30), (u * 104, w * 104, PZ - 90), (u * 100, w * 100, 336)], 3.4, 'black', 10)
    [box((s * 96, 0, PZ + 34), (12, 300, 3), lit('Tube')) for s in (-1, 1)]
    # the cold: two tanks of helium before the left wing, frosted pipes to the ring; the beam that lights it comes through the wing's wall
    for x in (-384, -266): drum((x, -192, F + 26), 46, 300, 'steel', 'z', 64, .3); [lathe((x, -192, z), [(46, -2.4), (47, -2.4), (47, 2.4), (46, 2.4)], S('dark'), 'z', 56) for z in (110, 210, 310)]; [strut((x + 34 * cos(a), -192 + 34 * sin(a), F), (x + 34 * cos(a), -192 + 34 * sin(a), 96), sq(7), S('dark'), (1, 0, 0)) for a in (.8, 2.35, 3.9, 5.5)]; pipe([(x, -192, 352), (x, -192, 372), (x, -120, 372), (x, -104, 372)], 6, 'zinc', 12, 18); gauge((x, -239, 160), -pi / 2, 9); sign((x, -238.6, 232), -pi / 2, 24, 'mind')
    pipe([(-220, -192, 92), (-104, -192, 92), (-104, -118, 92), (-104, -118, 36)], 7, 'zinc', 16, 20); lathe((-104, -118, 37), [(7, 0), (15, 0), (15, 3), (7, 3)], S('dark'), 'z', 32); [bolt((-104 + 11.5 * cos(a), -118 + 11.5 * sin(a), 40), 'z', S('zinc'), 1.3) for a in (.8, 2.35, 3.9, 5.5)]; lathe((-196, -192, 74), [(13, 0), (13, 34)], S('dark'), 'z', 28); wheel((-196, -192, 116), (0, 0, 1), 11, 'yellow'); lathe((-196, -192, 106), [(2, 0), (2, 10)], S('steel'), 'z', 10); port((-446, -40, 62), (-1, 0, 0), 14, 8, 'steel')
    lathe((-146, 0, 227), [(20, 0), (20, -10), (28, -10), (28, -17), (22, -17), (22, -34), (31, -34), (31, -40), (30, -41), (30, -66)], S('white'), 'x', 56); [ring((x, 0, 227), 'x', r_, 16, b=1.4) for x, r_ in ((-156, 24), (-180, 26))]; strut((-184, 0, F), (-184, 0, 200), sq(12), S('dark'), (1, 0, 0))
    # what cools it, on the wall behind: bright pipes from wing to wing
    [duct([(-320, 288, z), (-320, 330, z), (320, 330, z), (320, 288, z)], 22, [((x, 330, z), 'x') for x in (-210, -70, 70, 210)]) for z in (300, 362)]; [strut((x, 290, z), (x, 312, z), sq(8, 14), S('dark')) for x in (-210, 70, 210) for z in (300, 362)]
    # a deck before it all, a rail to lean on, the screen, the numbers
    deck(-214, 436, -300, -238, gate=(330, 418)); [grate(X + 4 + i * 74, X + 78 + i * 74, -238, -116, F + 26) for i in range(3)]; [strut((x, -122, 26), (x, -122, F + 23), sq(7), S('dark'), (1, 0, 0)) for x in (216, 322, 428)]; rail([(432, -238), (432, -118)], F + 28, 100, 'yellow')
    desk((265, -112.9, 190), 'right', 92, 56, 1); stop((324, -112.8, 160), -pi / 2); plate_((265, -112.9, 146), 'right', 20, 13, ('WILDWORKS', '03'), ('FUSION REACTOR', ''), ('600 kW', '10 kV'), ('50 Hz', 'No 03-0600')); title('03', (-156, -243.4, PZ + 38), 'right', 46); title('600', (439.4, 142, 152), 'front', 34); sign((439.2, 36, 152), 0, 22); sign((379, -113.2, 190), -pi / 2, 22)
    strip((-X + 6, -243.2, PZ + 3), (X - 6, -243.2, PZ + 3), 'right', 'LedGreen', 2.6); [strip((s * (X - 14), -164, F + 40), (s * (X - 14), -164, PZ - 100), 'right', 'LedGreen', 2.4) for s in (-1, 1)]; [shade((439, y, 252), 'front') for y in (-60, 142)]; [shade((x, 297, 252), 'left') for x in (-265, -52, 52, 379)]; shade((379, -113, 252), 'right')
    fan((322, 60, T + 5), 84, 'Fan'); rail([(214, -102), (430, -102), (430, 286), (214, 286)], T + 4, 100, 'dark'); rail([(-214, -102), (-430, -102), (-430, 286), (-214, 286)], T + 4, 100, 'dark'); drum((-400, 60, T + 40), 28, 150, 'steel', 'x', 48); [soft(box((x, 60, T + 12), (14, 54, 18), S('dark')), 1.) for x in (-370, -280)]; [eye((x, y, T + 4.8)) for x in (-420, -224, 224, 420) for y in (-90, 274)]
    socket(100, -306); beacon((430, -102, T + 106), 4); beacon((-X + 10, -234, PZ + 78), 5)
    lights(Ready=('LedGreen', 'Panel1'), Run=('Tube', 'Plasma'), Beacon=('Amber',))

# ---- what keeps the current: closed cabinets, their cells behind doors; one bar of five lamps tells from afar how full they are. Battery: 2.6 m long, BatteryS: 4.7 m
def store(no, X, y0, y1, T, cols, mid, fans, warm=None): # cols: the doors left and right of the middle; mid: how wide the middle is; warm: where on the roof its heater stands (molten sulfur has to stay hot)
    ground(X + 12, y0 - 20, y1 + 20, deep=60); house(-X, X, y0, y1, T); roof(-X, X, y0, y1, T, max(2, round(2 * X / 120))); h = T - F - 4; top = 66; low = h - top
    wall('right', (-X, y0, F + 2), cols, [(low, ['door'] * len(cols)), (top, ['vent'] * len(cols))]); wall('right', (mid / 2, y0, F + 2), cols, [(low, ['door'] * len(cols)), (top, ['vent'] * len(cols))]); n = round(2 * X / 110); wall('left', (X, y1, F + 2), [2 * X / n] * n, [(low, ['door'] * n), (top, ['vent', 'plain'] * n)])
    # the middle stands out a hand: the bar, a small screen, the red button
    soft(box((0, y0 - 5, F + 2 + h / 2), (mid - 2, 14, h), S('panel')), 1.2, 2); yf = y0 - 12; bz, bh = T - 24, 27; bx, px = -mid * .24, mid * .24; soft(box((bx, yf - 1, bz - 2.5 * bh + 1), (17, 4, 5 * bh + 8), S('ink')), 1.2, 2); [box((bx, yf - 2.6, bz - 5 * bh + i * bh), (18, 1.6, 1.4), S('dark')) for i in range(6)]; plate_((bx, yf - .2, F + 14), 'right', 18, 11, ('WILDWORKS', no), ('BATTERY' if no == '05' else 'SODIUM SULFUR BATTERY', ''), ('400 V', 'No ' + no + '-0012')); stop((mid / 2 - 10, yf, F + 14), -pi / 2)
    title(no, (-mid / 2 - cols[0] / 2 + 5, y0 - 3.4, F + 2 + low * .60), 'right', 30); sign((X - cols[0] / 2 + 14, y0 - 3.2, F + 2 + low * .60), -pi / 2, 20)
    # it sheds its heat at both ends: upright ribs before a dark plate
    for s in (-1, 1): box((s * (X + 1), (y0 + y1) / 2, T / 2 + 12), (3, y1 - y0 - 14, h - 14), S('dark')); m = int((y1 - y0 - 22) / 7); [soft(box((s * (X + 9), (y0 + y1) / 2 + (i - (m - 1) / 2) * 7, T / 2 + 12), (15, 1.5, h - 22), S('panel')), .4) for i in range(m)]; [strut((s * (X + 14), y0 + 8, z), (s * (X + 14), y1 - 8, z), sq(3, 5), S('dark')) for z in (F + 24, T - 18)]
    # the poles on the roof, thick cables down to the post where the player's wire comes in
    [fan((x, (y0 + y1) / 2 + 6, T + 5), 30, 'Fan' + (str(i) if len(fans) > 1 else '')) for i, x in enumerate(fans)]; soft(box((px, y0 + 30, T + 12), (46, 30, 16), S('dark')), 1.4, 2); q = T + 20
    for s in (-1, 1):
        x = px + s * 11; lathe((x, y0 + 30, q), [(5, 0), (5, 3), (3.4, 4), (3.4, 9), (4.6, 10), (4.6, 12)], S('red' if s < 0 else 'black'), 'z', 28); lathe((x, y0 + 30, q + 12), [(2, 0), (2, 5)], S('copper'), 'z', 20); soft(box((x, y0 + 26, q + 13.2), (7, 15, 1.4), S('copper')), .4); lathe((x, y0 + 30, q + 14), [(3.4, 0), (3.4, 2.6)], S('zinc'), 'z', 6)
        lathe((x, y0 + 20, q + 13.2), [(2.9, 0), (2.9, -9)], S('zinc'), 'y', 20); hose([(x, y0 + 13, q + 13.2)] + arc((x, y0 + 10, q + 13.2), (x, yf - 6, q + 13.2), (x, yf - 6, T + 5), 8) + [(x, yf - 6, T - 40), (x, yf - 6, 180), (x, yf - 6, 129)], 2.7, 'black', 16)   # an easy bend, then down the panel under clamps
    [(soft(box((px, yf - 3, z), (34, 6, 5), S('dark')), .6), [bolt((px + k * 14.6, yf - 6, z), 'y', S('zinc'), 1.2, -1) for k in (-1, 1)], [lathe((px + k * 11, yf - 6, z - 2.5), [(4, 0), (4, 5)], S('dark'), 'z', 20) for k in (-1, 1)]) for z in (T - 16, 156)]
    soft(box((px, yf - 7, 112), (36, 14, 36), S('white')), 1.4, 2); lathe((px, yf - 14, 112), [(5, 0), (5, -3)], S('dark'), 'y', 18); [lathe((px + k * 11, yf - 6, 129.5), [(4.4, 0), (4.4, 4), (3.4, 6)], S('zinc'), 'z', 18) for k in (-1, 1)]   # on the panel itself: every door swings free
    if warm: # burner, stack, two lagged pipes that go down to the cells
        hx, hy = warm; soft(box((hx, hy, T + 30), (92, 52, 46), S('panel')), 1.4, 2); [box((hx, hy - 26.6, T + 16 + 5 * i), (56, 1.4, 1.8), S('dark'), (.5, 0, 0)) for i in range(6)]; lathe((hx - 26, hy, T + 53), [(12, 0), (12, 3), (9, 4), (9, 74), (7, 74)], S('tint'), 'z', 40); lathe((hx - 26, hy, T + 132), [(15, 0), (15, 2), (3, 9)], S('dark'), 'z', 40); [strut((hx - 26 + 8 * cos(t), hy + 8 * sin(t), T + 124), (hx - 26 + 8 * cos(t), hy + 8 * sin(t), T + 133), sq(1.4), S('dark')) for t in (.5, 2.6, 4.7)]
        [duct([(hx + k * 44, hy + 8, T + 30), (hx + k * 150, hy + 8, T + 30), (hx + k * 150, hy + 8, T + 2)], 8.5, [((hx + k * 90, hy + 8, T + 30), 'x'), ((hx + k * 125, hy + 8, T + 30), 'x')]) for k in (-1, 1)]; [box((hx + k * 100, hy + 8, T + 13), (6, 14, 18), S('dark')) for k in (-1, 1)]; sign((hx + 20, hy - 27.4, T + 36), -pi / 2, 18, 'mind')
    strip((-X + 6, y0 - 3.6, T - 1), (-mid / 2 - 4, y0 - 3.6, T - 1), 'right', 'LedGreen', 2.2); strip((mid / 2 + 4, y0 - 3.6, T - 1), (X - 6, y0 - 3.6, T - 1), 'right', 'LedGreen', 2.2); [eye((s * (X - 18), y, T + 4.8)) for s in (-1, 1) for y in (y0 + 14, y1 - 14)]
    lights(Ready=('LedGreen',)); [([box((bx, yf - 3.2, bz - (4.5 - i) * bh + (j - 1.5) * 5.8), (10, .8, 3.6), lit('LedGreen')) for j in range(4)], G(f'Charge{i + 1}')) for i in range(5)]
CHARGE = lambda n: {f'Charge{i}': f'{n}Charge{i}' for i in range(1, 6)}
bigworks.APART['BatteryBig'] = dict(Fan='BatteryFan', Ready='BatteryReady', **CHARGE('Battery'))
@piece('BatteryBig', 2048)
def f(): store('05', 132, -56, 64, 226, [84], 96, (-72,))
bigworks.APART['BatterySBig'] = dict(Fan0='BatterySFanA', Fan1='BatterySFanB', Ready='BatterySReady', **CHARGE('BatteryS'))
@piece('BatterySBig', 4096)
def f(): store('06', 234, -78, 92, 262, [92, 92], 100, (-150, 150), (0, 52))

if __name__ == '__main__': bigworks.go()
