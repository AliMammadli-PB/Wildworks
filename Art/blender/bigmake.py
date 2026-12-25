"""The machines that were as small as a table, now of the size of the furnace and the assembler: they stand on the same skid, take from the belt at the same three mouths and give it back at the same one.
  python bigmake.py -- SynthBig        WW_FILM, WW_OUT, WW_QUICK as in bigworks.py
Same ground rules as modern.py: three darks to a machine, yellow where hands and feet must take care, what turns, slides or lights up is a model of its own."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bigpower import *
import bigworks, works
from plant import cords, port, drum, ladder, wheel
pieces.clear(); F = 24
def post(x, y): # where the player's wire comes in: at the edge of the skid, not before what one wants to look at
    strut((x, y, 23), (x, y, 98), sq(8), S('dark'), (1, 0, 0)); box((x, y, 24), (18, 14, 2), S('dark')); soft(box((x, y, 111), (24, 14, 30), S('paint')), .8); bolts((x, y - 7.1, 111), 'y', 19, 25, 2, 2, r=.7, s=-1); hose([(x, y + 7, 100), (x, y + 14, 84), (x - 2, y + 18, 50), (x - 2, y + 18, 24)], 1.8)
def link(X0, X1, w=206): # from the hoods over the belts into the house
    soft(box(((X0 + X1) / 2, 0, 66), (X1 - X0, w, 76), S('dark')), .6)
def hall(x0, x1, y0, y1, T, front, base=108): # a house on the skid. front: (left, right) of the opening. The belts run in and out below base, so the sheets there are whole
    frame(x0, x1, y0, y1, F, T); box(((x0 + x1) / 2, (y0 + y1) / 2, F + 1), (x1 - x0, y1 - y0, 3), S('dark')); w = y1 - y0
    for x, s, face, at in ((x0, -1, 'back', (x0, y1, base + 2)), (x1, 1, 'front', (x1, y0, base + 2))):
        soft(box((x + s * 1.4, (y0 + y1) / 2, (F + base) / 2 + 1), (3, w - 6, base - F - 4), S('panel')), .4); bolts((x + s * 3, (y0 + y1) / 2, (F + base) / 2), 'x', w - 22, base - F - 16, 5, 2, r=.9, s=s); wall(face, at, [w / 2] * 2, [(T - base - 64, ['plain', 'plain']), (60, ['vent', 'plain'] if s > 0 else ['plain', 'vent'])])
    wall('left', (x1, y1, F + 2), [(x1 - x0) / 2] * 2, [(T - F - 74, ['door', 'door']), (68, ['vent', 'vent'])])

# ---- the molecular assembler: a clean, bright chamber, a bed of light, a bridge over it that carries the needles
bigworks.LOOSE.add('Pull'); bigworks.APART['SynthBig'] = dict(Head='SynthHead', FanA='SynthFanA', FanB='SynthFanB', Ready='SynthReady', Run='SynthRun')
@piece('SynthBig', 4096)
def f():
    skid(146, 194); gates('blue2'); out('blue2'); x0, x1, y0, y1, T = -104, 104, -58, 182, 300; A, B = -94, 40; hall(x0, x1, y0, y1, T, (A, B)); link(-113, x0 - 3); link(x1 + 3, 130); roof(x0, x1, y0, y1, T, 2)
    wall('right', (x0, y0 - 3.4, 236), [104, 104], [(62, ['plain', 'plain'])]); wall('right', (B + 6, y0, F + 2), [x1 - B - 6], [(208, ['plain'])]); [soft(box((x, y0 + 6, 130), (12, 16, 210), S('dark')), 1.) for x in (x0 + 5, B)]; soft(box(((A + B) / 2, y0 + 4, 231), (B - A + 10, 16, 10), S('dark')), 1.)
    # the chamber
    m = (A + B) / 2; w = B - A; box((m, 62, 130), (w + 8, 4, 212), S('white')); [box((x, 0, 130), (3, 120, 212), S('white')) for x in (A - 2, B - 4)]; box((m, 0, 233), (w, 120, 3), S('white')); box((m, 0, F + 3), (w, 120, 2), S('steel')); [box((m, y, 230.4), (w - 26, 9, 2.4), lit('Tube')) for y in (-34, 4, 42)]
    [box((m - w / 2 + w * (i + .5) / 4, 59.6, 130), (.8, .8, 200), S('ink')) for i in range(4)]; q = len(parts); [slats((0, 0, 0), -pi / 2, 44, 22, 6, 'dark')]; set_down(q, (m, 59, 52))
    # the bed: a heavy table on four soft feet, light from below, what is being built lies on it in rows
    soft(box((m, 0, 60), (92, 78, 56), S('panel')), 2, 2); [lathe((m + a * 38, b * 30, F + 4), [(7, 0), (7, 4), (5, 4), (5, 6)], S('rubber'), 'z', 28) for a in (-1, 1) for b in (-1, 1)]; [box((m + a * 23, -39.4, 60), (43, 1, 46), S('white')) for a in (-1, 1)]; [soft(box((m + a * 23, -40.6, 77), (16, 2, 2), S('steel')), .5) for a in (-1, 1)]; soft(box((m, 0, 92), (108, 92, 8), S('gloss')), 1.2, 2); box((m, 0, 96.4), (80, 62, 1), lit('Bed')); [box((m + s * 45, 0, 97), (5, 76, 2.4), lit('Tube')) for s in (-1, 1)]; [box((m, s * 36, 97), (85, 4, 2.4), lit('Tube')) for s in (-1, 1)]
    r = random.Random(14); [(soft(box((m - 32 + 12.8 * i, -22 + 14.6 * j, 97.8), (9.4, 9.4, 1.8), S('dark')), .3), box((m - 32 + 12.8 * i, -22 + 14.6 * j, 99), (6.4, 6.4, .9), S('copper' if (i + j) % 2 else 'steel')), [box((m - 32 + 12.8 * i + k * 3.9, -22 + 14.6 * j, 98.8), (.5, 6, .5), S('copper')) for k in (-1, 1)]) for i in range(6) for j in range(4) if r.random() < .86]
    for s in (-1, 1): # two rails the bridge runs on
        [soft(box((m + s * 58, y, 118), (9, 9, 52), S('dark')), .8) for y in (-38, 38)]; soft(box((m + s * 58, 0, 148), (12, 100, 9), S('dark')), 1.); box((m + s * 58, 0, 153.4), (4, 98, 2), S('steel')); [box((m + s * 58, y, 154), (7, 3, 6), S('rubber')) for y in (-47, 47)]
    G('Body'); [soft(box((m + s * 58, 0, 160), (15, 26, 11), S('panel')), 1.2, 2) for s in (-1, 1)]; soft(box((m, 0, 172), (128, 18, 15), S('white')), 1.6, 2); box((m, -9.6, 175), (116, 1.4, 2.4), S('steel')); box((m, -9.6, 168), (116, 1.4, 2.4), S('steel')); strip((m - 54, -9.4, 178.6), (m + 54, -9.4, 178.6), 'right', 'Calm', 1.4)
    soft(box((m - 12, -16, 168), (30, 13, 34), S('panel')), 1.6, 2); sign((m - 12, -22.7, 174), -pi / 2, 10); soft(box((m - 12, -13, 142), (22, 18, 20), S('gloss')), 1.4, 2); lathe((m - 12, -13, 120), [(4, 0), (8, 3), (8, 12)], S('dark'), 'z', 28); [lathe((m - 12 + 4.4 * k, -13 + abs(k) * 1.2, 100.6 + abs(k) * 3), [(.25, 0), (.45, 6), (1.3, 8), (1.3, 22)], S('copper'), 'z', 14) for k in (-1, 0, 1)]
    hose([(m - 12, -6, 184), (m - 6, 4, 200), (m + 18, 8, 204), (m + 40, 6, 192), (m + 48, 2, 180)], 2.2, 'black', 12); G('Head', (m, 0, 172)); G('Body')
    [strut((m + s * 58, 47, 159), (m + s * 58, 60, 159), sq(3), S('dark')) for s in (-1, 1)]; lathe((m, 40, 224), [(5, 0), (9, -6), (9, -10)], S('dark'), 'z', 28)
    # clean glass before it, two leaves that slide, each in clamps of steel (the glass itself is a model of its own: pane())
    for z in (F + 6, 223): soft(box((m, y0 + 3, z), (w - 12, 5, 5), S('dark')), .6); box((m, y0 + 1, z + (3 if z < 99 else -3)), (w - 14, 2.4, 1.6), S('steel'))
    G('Body'); [soft(box((m + s * 8, y0 - 1.4, 118), (2.2, 2.2, 44), S('steel')), .8, 2) for s in (-1, 1)]; [lathe((m + s * 8, y0 - .6, 118 + k * 17), [(.9, 0), (.9, 3.4)], S('steel'), 'y', 12) for s in (-1, 1) for k in (-1, 1)]; [soft(box((m + s * x, y0 + 2, z), (5, 3.4, 7), S('steel')), .5) for s in (-1, 1) for x in (4, 58) for z in (34, 217)]; G('Pull')   # the grips hold on to the glass
    # who runs it
    c = (B + 6 + x1) / 2; desk((c, y0 - 2.9, 176), 'right', 50, 34, 1); stop((c + 14, y0 - 2.8, 136), -pi / 2); plate_((c - 8, y0 - 2.9, 136), 'right', 20, 13, ('WILDWORKS', '14'), ('MOLECULAR ASSEMBLER', ''), ('120 kW', '400 V'), ('50 Hz', 'No 14-0021')); soft(box((c, y0 - 4, 76), (48, 4, 50), S('panel')), .8, 2); [bolt((c + a * 21, y0 - 6.2, 76 + b * 22), 'y', S('zinc'), .9, -1) for a in (-1, 1) for b in (-1, 1)]; sign((c, y0 - 6.4, 78), -pi / 2, 20, 'mind')
    title('14', (x0 + 30, y0 - 6.8, 266), 'right', 38); strip((A - 4, y0 - 6.8, 241), (B + 6, y0 - 6.8, 241), 'right', 'LedGreen', 2.4)
    # its gases: three bottles in a rack on the side where nobody works, thin copper lines up the wall and in
    q = len(parts); gx, gy = 0, 0; box((gx, gy + 12, 88), (76, 2, 128), S('dark')); box((gx, gy, 26), (76, 28, 4), S('dark')); [strut((gx + a * 37, gy + 12, F), (gx + a * 37, gy + 12, 154), sq(5), S('dark'), (1, 0, 0)) for a in (-1, 1)]
    for i, k in enumerate(('paint', 'gloss', 'tint')): x = gx + (i - 1) * 24; drum((x, gy, 28), 10, 116, k, 'z', 36, .55); lathe((x, gy, 144), [(3.4, 0), (3.4, 5), (2, 6), (2, 11)], S('copper'), 'z', 20); wheel((x, gy, 156), (0, 0, 1), 4, 'red' if i == 0 else 'dark'); gauge((x, gy - 3.6, 151), -pi / 2, 3.4); lathe((x, gy, 60), [(10, 0), (10.6, 0), (10.6, 4), (10, 4)], S('yellow' if i == 0 else 'steel'), 'z', 36); tube([(x, gy + 2, 151), (x, gy + 14, 151), (x, gy + 14, 206), (x, gy + 34, 206)], .9, S('copper'), 12); lathe((x, gy + 19, 206), [(2.2, 0), (2.2, 2)], S('zinc'), 'y', 16)
    [strut((gx - 37, gy - 11.4, z), (gx + 37, gy - 11.4, z), sq(1.4, 4), S('yellow')) for z in (58, 112)]; [strut((gx + a * 37, gy - 11.4, z), (gx + a * 37, gy + 12, z), sq(1.4, 4), S('yellow')) for z in (58, 112) for a in (-1, 1)]; set_down(q, (-127, 146, 0), -pi / 2); soft(box((-92, 146, 206), (8, 62, 8), S('dark')), .8)
    # air: two filters on the roof, each with its fan, a short stack for what the needles give off
    for x, n in ((-52, 'FanA'), (52, 'FanB')): soft(box((x, 34, T + 24), (92, 120, 38), S('panel')), 1.6, 2); [slats((x, 34 + s * 60, T + 23), s * pi / 2, 74, 24, 6, 'dark') for s in (-1, 1)]; fan((x, 34, T + 44), 38, n)
    lathe((78, 148, T + 4), [(12, 0), (12, 3), (9, 4), (9, 70), (7, 70)], S('tint'), 'z', 36); lathe((78, 148, T + 80), [(15, 0), (15, 2), (3, 9)], S('dark'), 'z', 36); [strut((78 + 8 * cos(t), 148 + 8 * sin(t), T + 70), (78 + 8 * cos(t), 148 + 8 * sin(t), T + 81), sq(1.4), S('dark')) for t in (.5, 2.6, 4.7)]
    rail([(x0 + 4, y0 + 4), (x1 - 4, y0 + 4), (x1 - 4, y1 - 4), (x0 + 4, y1 - 4), (x0 + 4, y0 + 4)], T + 4, 88, 'dark'); beacon((x0 + 6, y0 + 6, T + 92), 4); [shade((x, y1 + 3, 246), 'left') for x in (-52, 52)]; shade((c, y0 - 3, 226), 'right')
    post(130, -178); service([(128, -160, 26), (128, -160, 12), (111, -150, 12), (111, 168, 12), (111, 168, 430)], (-7, 0, 0)); box((m, y0 - 40, F + .4), (w, 60, .8), S('rubber'))
    lights(Ready=('LedGreen', 'Panel1'), Run=('Tube', 'Bed'))
def pane(name, leaves, y, z, h): # clear glass, a little dark at its edges: a model of its own, for it wants another material. leaves: (middle, width). No sheet, no shadow
    m = bpy.data.materials.get('GX_ClearGlass') or bpy.data.materials.new('GX_ClearGlass'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.05, .075, .07, 1); b.inputs['Roughness'].default_value = .02; b.inputs['Alpha'].default_value = .07; m.surface_render_method = 'BLENDED'; bpy.ops.object.select_all(action='DESELECT'); q = len(parts)
    for x, w in leaves: soft(box((x, y, z), (w, 1, h), m), .2)
    for o in parts[q:]: o.select_set(True); bpy.context.view_layer.objects.active = o
    len(leaves) > 1 and bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = 'GX_' + name; bpy.ops.export_scene.gltf(filepath=str(works.OUT / f'GX_{name}.glb'), export_format='GLB', use_selection=True, export_apply=True, export_yup=True); print('WW', name, [round(v * 100) for v in o.dimensions]); del parts[q:]; bpy.data.objects.remove(o)
PANES = dict(SynthBig=('SynthGlass', [(-57.6, 60), (3.6, 60)], -54, 125, 190), ServerBig=('ServerGlass', [(-103, 66), (-36, 66), (31, 66)], -98, 108, 158))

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
bigworks.APART['ServerBig'] = dict(Carriage='ServerCarriage', **{f'Fan{k}': f'ServerFan{k}' for k in 'ABCD'}, Ready='ServerReady', Run='ServerRun')
@piece('ServerBig', 4096)
def f(): # long and low, all glass in front, four fans in a row: nobody takes it for the assembler
    skid(146, 194); x0, x1, y0, y1, T = -145, 145, -100, 124, 212; A, B = -138, 66; hatch(-158, -143, 0); out('blue2'); frame(x0, x1, y0, y1, F, T); box((0, 12, F + 1), (290, 221, 3), S('dark')); roof(x0, x1, y0, y1, T, 3)
    wall('back', (x0, y1, F + 2), [75, 74, 75], [(94, ['plain', '', 'plain']), (92, ['vent', 'plain', 'vent'])]); wall('front', (x1, y0, F + 2), [75, 74, 75], [(94, ['plain', '', 'plain']), (92, ['vent', 'plain', 'vent'])]); wall('left', (x1, y1, F + 2), [72.5] * 4, [(186, ['door'] * 4)]); wall('right', (B + 6, y0, F + 2), [x1 - B - 6], [(186, ['plain'])]); [soft(box((s * 146.4, 0, 34), (3, 76, 20), S('panel')), .4) for s in (-1, 1)]
    m, w = (A + B) / 2, B - A; [soft(box((x, y0 + 6, 115), (12, 18, 182), S('dark')), 1.) for x in (x0 + 5, B)]; soft(box((m, y0 + 3, 200), (w + 12, 20, 22), S('dark')), 1.); box((m, -36, 108), (w + 8, 4, 166), S('ink')); [box((x, -68, 108), (3, 64, 166), S('white')) for x in (A - 1, B - 6)]; box((m, -68, 190), (w, 64, 3), S('white')); box((m, -68, F + 3), (w, 64, 2), S('white'))
    box((m, -88, 187.4), (w - 14, 7, 2.4), lit('Tube')); mx = -8
    for i, c in enumerate((-107, -49, 32)): soft(box((c, -44, 108), (56, 18, 164), S('dark')), 1.); rack((c, -54, F + 5), 56, 158)
    [box((x, -57, 108), (1.8, 1.8, 150), lit('Tube')) for x in (-78, -19.4, 2.6)]   # light between the racks
    # the mast between them, a chain, a carriage with a drive in its grip
    soft(box((mx, -46, 108), (18, 18, 164), S('panel')), .8); [soft(box((mx + s * 6, -56, 108), (3, 4, 158), S('steel')), .5) for s in (-1, 1)]; [box((mx, -55.4, 34 + 6 * i), (3, 1.6, 3), S('zinc')) for i in range(25)]; [soft(box((mx, -56, z), (18, 9, 7), S('dark')), .8) for z in (33, 183)]; G('Body')
    soft(box((mx, -61, 118), (19, 7, 26), S('panel')), 1.2, 2); [lathe((mx + a * 6, -58, 118 + b * 9), [(2.6, -1.6), (2.6, 1.6)], S('zinc'), 'x', 20) for a in (-1, 1) for b in (-1, 1)]; soft(box((mx, -69, 114), (34, 10, 5), S('yellow')), .8, 2); [soft(box((mx + s * 15, -76, 114), (2.4, 10, 7), S('dark')), .5) for s in (-1, 1)]; soft(box((mx, -76, 114), (25, 12, 6), S('steel')), .6); box((mx, -82.2, 114), (20, .6, 3), S('ink')); box((mx + 8, -82.6, 114), (2, .4, 1.2), lit('Screen')); strip((mx - 7, -64.6, 127), (mx + 7, -64.6, 127), 'right', 'Calm', 1.4); G('Carriage', (mx, -61, 118)); G('Body')
    # three leaves of glass, their rails, clamps and grips
    for z in (F + 3, 189): soft(box((m, y0 + 1, z), (w - 6, 6, 5), S('dark')), .6); box((m, y0 - 2.4, z), (w - 8, 1.4, 2), S('steel'))
    G('Body'); [soft(box((x, y0 - .4, 108), (2.2, 2.2, 44), S('steel')), .8, 2) for x in (-77, -10, 5)]; [soft(box((c + s * 26, y0 + 2, z), (5, 3.4, 6), S('steel')), .5) for c in (-103, -36, 31) for s in (-1, 1) for z in (32, 184)]; G('Pull')
    # who runs it: a slim panel at the right, the number over it
    c = (B + 6 + x1) / 2; title('15', (c, y0 - 3.4, 182), 'right', 42); strip((A - 4, y0 - 7.4, 199), (B + 4, y0 - 7.4, 199), 'right', 'LedGreen', 2.4); desk((c, y0 - 2.9, 134), 'right', 58, 40, 1); stop((c + 20, y0 - 2.8, 98), -pi / 2); plate_((c - 10, y0 - 2.9, 98), 'right', 22, 14, ('WILDWORKS', '15'), ('COMPUTER HALL', ''), ('90 kW', '400 V'), ('50 Hz', 'No 15-0008')); sign((c, y0 - 3, 56), -pi / 2, 20)
    # one long chest on the roof, four fans in a row, ribs that shed heat along its front
    soft(box((0, 12, T + 22), (280, 118, 34), S('panel')), 1.6, 2); [fan((-105 + 70 * i, 12, T + 40), 26, f'Fan{k}') for i, k in enumerate('ABCD')]; [soft(box((-133 + 7 * i, -50, T + 22), (1.6, 10, 28), S('dark')), .4) for i in range(39)]; [strut((-136, -54, z), (136, -54, z), sq(3, 2), S('dark')) for z in (T + 12, T + 32)]
    # its cold water, behind: a pump house of its own, two lagged pipes up and into the chest
    gx, gy = -96, 160; soft(box((gx, gy, F + 48), (84, 52, 92), S('dark')), 1.); q = len(parts); cover(84, 92, 'vent'); set_down(q, (gx, gy + 26, F + 48), pi / 2); soft(box((gx, gy, F + 96), (90, 58, 5), S('panel')), 1.2, 2); [(duct([(gx + k, gy + 4, F + 96), (gx + k, gy + 4, T + 24), (gx + k, 66, T + 24)], 6.5, [((gx + k, gy + 4, 170), 'z')]), lathe((gx + k, gy + 4, F + 98), [(6.5, 0), (10, 0), (10, 3), (6.5, 3)], S('zinc'), 'z', 28), box((gx + k, 136, 170), (5, 40, 5), S('dark'))) for k in (-20, 20)]; gauge((gx + 32, gy + 27, F + 84), pi / 2, 4.6)
    [shade((x, y1 + 3, 196), 'left') for x in (30, 104)]; beacon((x1 - 6, y0 + 6, T + 5), 4); post(130, -178); service([(128, -160, 26), (128, -160, 12), (96, -150, 12), (96, 133, 12), (96, 133, 360)], (0, -7, 0)); box((m, y0 - 30, F + .4), (w - 20, 44, .8), S('rubber'))
    lights(Ready=('LedGreen', 'LedAmber', 'Panel1'), Run=('Tube',))
# ---- the refinery: two black columns over a fired heater, a pump one sees turning, what cannot be used burns off at the top of a stack
def column(x, y, r, z0, z1, lines, decks, hole): # lagged sheets with a bright hoop at every joint, a dished head; decks: heights of the ring decks; hole: the direction of the ladder
    lathe((x, y, F), [(r + 9, 0), (r + 9, 3), (r + 4, 3), (r + .6, z0 - F)], S('dark'), 'z', 56); [bolt((x + (r + 6.6) * cos(a), y + (r + 6.6) * sin(a), F + 3), 'z', S('zinc'), 1.5) for a in [2 * pi * i / 16 for i in range(16)]]; n = round((z1 - z0) / 74); h = (z1 - z0) / n
    for i in range(n): z = z0 + i * h; lathe((x, y, z), [(r, 0), (r, h)], S(('paint', 'paint2', 'paint3')[(i * 2 + lines) % 3]), 'z', 64); lathe((x, y, z + h - 2), [(r, 0), (r + 1, .4), (r + 1, 3.6), (r, 4)], S('steel' if i % 2 else 'dark'), 'z', 64); a = hole + 2.2 + i * .9; box((x + (r + .3) * cos(a), y + (r + .3) * sin(a), z + h / 2), (1, 5, h - 5), S('dark'), (0, 0, a))
    lathe((x, y, z1), [(r, 0), (r * .93, r * .28), (r * .72, r * .52), (r * .36, r * .68), (r * .3, r * .70), (r * .3, r * .95)], S('panel'), 'z', 64)
    for z in decks:
        R_ = r + 46; ways = [hole + .42 + (2 * pi - .84) * i / 14 for i in range(15)]; lathe((x, y, z - 5), [(r + 1, 0), (R_, 0), (R_, 5), (r + 1, 5)], S('dark'), 'z', 48); rail([(x + (R_ - 2) * cos(a), y + (R_ - 2) * sin(a)) for a in ways], z, 100, 'dark'); [strut((x + (r - 1) * cos(a), y + (r - 1) * sin(a), z - 40), (x + (R_ - 5) * cos(a), y + (R_ - 5) * sin(a), z - 5), sq(5), S('dark')) for a in [hole + .5 + 2 * pi * i / 8 for i in range(8)]]
        tube([(x + (R_ + .6) * cos(a), y + (R_ + .6) * sin(a), z - 2.5) for a in ways], 1.3, lit('LedGreen'), 8)
bigworks.APART['RefineryBig'] = dict(Wheel='RefineryWheel', Fan='RefineryFan', Ready='RefineryReady', Run='RefineryRun')
@piece('RefineryBig', 4096)
def f():
    skid(146, 194); ax, ay, bx, by = -72, 92, 62, 118; column(ax, ay, 48, 70, 640, 0, (300, 520), -pi / 2 - .5); column(bx, by, 32, 62, 440, 1, (), 0)
    a = -pi / 2 - .5; [ladder(ax + (48 + 6) * cos(a), ay + (48 + 6) * sin(a), z0, z1, a, 'yellow') for z0, z1 in ((F, 398), (300, 618))]
    # the heater: a black house with a fire one can see, the screen beside it
    x0, x1, y0, y1, T = -6, 136, -112, 40, 262; house(x0, x1, y0, y1, T); roof(x0, x1, y0, y1, T, 1); wall('front', (x1, y0, F + 2), [76, 76], [(160, ['door', 'plain']), (72, ['vent', 'vent'])]); wall('back', (x0, y1, F + 2), [76, 76], [(160, ['plain', 'plain']), (72, ['vent', 'plain'])]); wall('left', (x1, y1, F + 2), [71, 71], [(160, ['plain', 'plain']), (72, ['plain', 'vent'])]); wall('right', (x0, y0, F + 2), [142], [(20, ['plain'])]); wall('right', (x0, y0, 194), [142], [(64, ['plain'])]); wall('right', (x0 + 82, y0, F + 22), [60], [(148, ['plain'])])
    c, z = x0 + 41, 120; soft(box((c, y0 - 3, z), (80, 11, 146), S('cast')), 1.6, 2); box((c, y0 - 8.8, z), (50, 1, 96), lit('Coals')); [soft(box((c + s * 31, y0 - 11, z), (13, 9, 122), S('cast')), .8) for s in (-1, 1)]; [soft(box((c, y0 - 11, z + s * 54), (50, 9, 13), S('cast')), .8) for s in (-1, 1)]; [box((c - 20 + i * 8, y0 - 12.6, z), (3.4, 2.6, 97), S('cast')) for i in range(6)]; [strut((c - 30, y0 - 15.4, z + k * 30), (c + 30, y0 - 15.4, z + k * 30), sq(2.4, 4), S('cast')) for k in (-1, 1)]; [lathe((c - 36, y0 - 13, z + k * 30 - 5), [(3, 0), (3, 10)], S('steel'), 'z', 18) for k in (-1, 1)]
    [box((c + 31, y0 - 17, z + k * 8), (2.4, 6, 2.4), S('steel')) for k in (-1, 1)]; soft(strut((c + 31, y0 - 20, z - 12), (c + 31, y0 - 20, z + 12), sq(3, 2.6), S('steel'), (1, 0, 0)), .6); [bolt((c + sx * 36, y0 - 8.6, z + k * 23), 'y', S('steel'), 1.6, -1) for sx in (-1, 1) for k in (-2.9, 2.9)]
    d = x0 + 112; desk((d, y0 - 2.9, 166), 'right', 48, 34, 1); stop((d + 14, y0 - 2.8, 130), -pi / 2); plate_((d - 8, y0 - 2.9, 130), 'right', 20, 13, ('WILDWORKS', '16'), ('REFINERY', ''), ('55 kW', '400 V'), ('50 Hz', 'No 16-0016')); sign((d, y0 - 3, 88), -pi / 2, 22, 'mind'); title('16', (x0 + 34, y0 - 3.4, 228), 'right', 40); strip((x0 + 4, y0 - 3.6, 197), (x1 - 4, y0 - 3.6, 197), 'right', 'LedGreen', 2.4); shade((d, y0 - 3, 204), 'right')
    # on its roof a cooler with a fan, a drum for what has turned to liquid again
    soft(box((92, -60, T + 26), (82, 90, 42), S('panel')), 1.6, 2); [slats((92, -60 + s * 45, T + 25), s * pi / 2, 66, 28, 6, 'dark') for s in (-1, 1)]; fan((92, -60, T + 47), 34, 'Fan'); [soft(box((x, 14, T + 14), (9, 36, 22), S('dark')), 1.) for x in (20, 108)]; drum((0, 14, T + 38), 21, 128, 'steel', 'x', 56, .3); [lathe((x, 14, T + 38), [(21, -2), (21.8, -2), (21.8, 2), (21, 2)], S('dark'), 'x', 48) for x in (20, 64, 108)]
    # what comes in goes through the pump, up into the tall column; its vapour over the top into the second one; the rest leaves on the right
    port((-150, 0, 62), (-1, 0, 0), 16, 8, 'steel'); port((150, 0, 62), (1, 0, 0), 16, 8, 'steel'); [strut((s * 139, 0, F), (s * 139, 0, 53), sq(8), S('dark'), (1, 0, 0)) for s in (-1, 1)]
    py, pz = -96, 66; soft(box((-78, py, 34), (112, 44, 20), S('dark')), 1.6, 2); [bolt((-78 + i * 50, py + s * 17, 44.4), 'z', S('zinc'), 1.4) for i in (-1, 1) for s in (-1, 1)]; motor((-32, py, pz), (-1, 0, 0), 17, 40, 'dark'); [soft(box((x, py, 50), (8, 30, 14), S('dark')), .8) for x in (-60, -40, -104)]
    lathe((-122, py, pz), [(10, 0), (22, 2), (26, 6), (26, 20), (22, 24), (12, 26), (9, 27)], S('panel'), 'x', 48); ring((-97, py, pz), 'x', 23, 12, b=1.2, s=1); G('Body'); lathe((-95, py, pz), [(4, 0), (4, 5), (13, 5), (14, 6), (14, 13), (13, 14), (4, 14), (4, 21)], S('steel'), 'x', 40); [box((-85.5, py + 13.6 * cos(a), pz + 13.6 * sin(a)), (6, 4, 2), S('yellow' if i % 4 == 0 else 'dark'), (a, 0, 0)) for i, a in enumerate([2 * pi * k / 8 for k in range(8)])]; G('Wheel', (-85.5, py, pz)); G('Body')
    pipe([(-136, 0, 62), (-128, 0, 62), (-128, -66, 62), (-134, -66, 66), (-134, py, 66), (-121, py, 66)], 7.4, 'steel', 9, 24, False); pipe([(-109, py, 88), (-109, py, 178), (-98, -14, 178), (-92, 50, 178)], 7.4, 'steel', 14, 24, False); lathe((-109, py, 86), [(12, 0), (12, 3), (12, 6)], S('dark'), 'z', 32); wheel((-109, py - 16, 128), (0, -1, 0), 9, 'yellow'); lathe((-109, py - 7, 128), [(3, 0), (3, -9)], S('dark'), 'y', 16); lathe((-109, py, 120), [(9, 0), (11, 2), (11, 14), (9, 16)], S('dark'), 'z', 32); gauge((-109, py - 7.4, 156), -pi / 2, 5)
    pipe([(ax, ay, 676), (ax, ay, 708), (bx, by, 708), (bx, by, 470)], 9, 'steel', 22, 28, False); pipe([(ax + 40, ay - 10, 240), (34, 84, 240), (54, 96, 240)], 6, 'steel', 12, 22, False); pipe([(bx, by - 28, 330), (bx, 14, 330), (bx, 14, T + 56)], 6, 'steel', 14, 22, False); pipe([(130, 0, 62), (142, 0, 62)], 7.4, 'steel', 4, 24, False)
    pipe([(bx - 8, by - 26, 120), (bx - 8, 30, 120)], 6, 'steel', 4, 22, False)
    # the flare
    fx, fy = 122, 168; lathe((fx, fy, F), [(17, 0), (17, 3), (9, 5), (9, 660), (11, 664), (11, 700), (9, 702), (9, 690)], S('tint'), 'z', 36); [strut((fx, fy, z), (bx + 18, by + 14, z), sq(5), S('dark')) for z in (180, 300, 420)]; [lathe((fx, fy, z), [(9, -3), (10.4, -3), (10.4, 3), (9, 3)], S('dark'), 'z', 32) for z in (180, 300, 420, 560)]; pipe([(bx + 20, by + 10, 394), (fx - 10, by + 10, 394), (fx - 6, fy - 4, 394)], 4.4, 'steel', 9, 18, False)
    # a rail before the pump and the fire
    [strut((-140, -150, z), (-8, -150, z), sq(3.4, 2.4), S('yellow')) for z in (72, 112)]; [(strut((x, -150, F), (x, -150, 113), sq(3.4), S('yellow'), (1, 0, 0)), box((x, -150, F + 1), (9, 7, 1), S('yellow')), [bolt((x + s * 3, -150, F + 1.5), 'z', S('zinc'), .8) for s in (-1, 1)]) for x in (-138.4, -74, -9.6)]
    post(130, -178); service([(128, -160, 26), (128, -160, 12), (-6, -150, 12), (-6, 176, 12), (-6, 176, 690)], (-36, -45, 0)); beacon((x0 + 6, y0 + 6, T + 5), 4); beacon((ax, ay + 20, 668), 3.4); lathe((c, y1 - 30, T), [(1, 0), (1, .1)], S('dark'), 'z', 12)
    lights(Ready=('LedGreen', 'Panel1'), Run=('Tube', 'Coals'))
# ---- the oil well: a pumpjack twice a man's height at its shoulder. The four parts of its linkage are models of their own, drawn as they stand when the beam lies level:
# crank about (-84, 116) with its pin towards -X, 32 long; arms from the tail (-116, 464) down to the pin; beam about (0, 504); the rod goes straight up and down at x 116
bigworks.APART['OilRigBig'] = dict(Crank='OilRigCrank', Arms='OilRigArms', Beam='OilRigBeam', Rod='OilRigRod', Ready='OilRigReady', Run='OilRigRun')
@piece('OilRigBig', 4096)
def f():
    skid(226, 150); K = 'dark'
    for s in (-1, 1): soft(strut((-222, s * 46, 34), (140, s * 46, 34), hbeam(18, 22, 2.4), S(K)), .4)
    [soft(strut((x, -46, 34), (x, 46, 34), hbeam(16, 20, 2.2), S(K)), .4) for x in (-126, -52, 56, 96)]
    # the post: four closed legs, bars between them, a saddle on top
    leg = lambda sx, sy, z: Vector((sx * (54 - 42 * (z - 44) / 436), sy * (46 - 30 * (z - 44) / 436), z)); Z = (44, 150, 256, 362)
    for sx in (-1, 1):
        for sy in (-1, 1): soft(strut(leg(sx, sy, 44), leg(sx, sy, 480), sq(13), S('panel'), (1, 0, 0)), 1., 2); soft(box((sx * 54, sy * 46, 47), (28, 24, 4), S(K)), .6); [bolt((sx * 54 + a * 10, sy * 46 + b * 8.6, 49), 'z', S('zinc'), 1.7) for a in (-1, 1) for b in (-1, 1)]
    for i, z in enumerate(Z[1:]):
        for a, b in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1))): strut(leg(*a, z), leg(*b, z), sq(7), S(K)); z0 = Z[i]; strut(leg(*(a if i % 2 else b), z0 + 6), leg(*(b if i % 2 else a), z - 5), sq(5), S(K))
    soft(box((0, 0, 484), (46, 54, 10), S(K)), 1., 2); [soft(box((0, s * 22, 500), (28, 11, 32), S('cast')), 2.4, 2) for s in (-1, 1)]; lathe((0, -31, 504), [(7, 0), (7.6, 1), (7.6, 61), (7, 62)], S('steel'), 'y', 32); [bolt((a * 17, s * 22, 489), 'z', S('zinc'), 1.8) for a in (-1, 1) for s in (-1, 1)]
    q = len(parts); [strut((0, s * 13, -17), (0, s * 13, 440), sq(3.4, 2), S('yellow'), (1, 0, 0)) for s in (-1, 1)]; [tube([(0, -13, 14 + i * 27), (0, 13, 14 + i * 27)], 1.4, S('zinc'), 8) for i in range(16)]; t = math.atan2(42, 436); [o.data.transform(Matrix.Translation((.665, 0, .40)) @ Matrix.Rotation(-t, 4, 'Y')) for o in parts[q:]]; [strut(leg(1, s * .28, z) + Vector((4, 0, 0)), leg(1, s * .28, z) + Vector((13, 0, 0)), sq(3), S('yellow')) for s in (-1, 1) for z in (*Z[1:], 440)]
    # gearbox and the motor in a black house
    soft(box((-84, 0, 58), (92, 76, 30), S(K)), 1.4, 2); soft(box((-84, 0, 106), (88, 74, 68), S('panel')), 5, 3); soft(box((-84, 0, 116), (96, 82, 5), S('panel')), .8); [bolt((-84 + x, s * 38.6, 118.5), 'z', S('zinc'), 1.6) for x in (-40, -20, 0, 20, 40) for s in (-1, 1)]; [lathe((-84, s * 37, 116), [(19, 0), (19, s * 5), (14, s * 7)], S('cast'), 'y', 40) for s in (-1, 1)]; lathe((-84, -62, 116), [(9, 0), (9, 124)], S('steel'), 'y', 36); lathe((-70, 0, 140), [(5, 0), (5, 7), (8, 8), (8, 12), (3, 14)], S('steel'), 'z', 24)
    x0, x1, y0, y1, T = -220, -136, -72, 72, 200; house(x0, x1, y0, y1, T); roof(x0, x1, y0, y1, T, 1); wall('right', (x0, y0, F + 2), [84], [(110, ['door']), (64, ['vent'])]); wall('left', (x1, y1, F + 2), [84], [(110, ['door']), (64, ['vent'])]); wall('back', (x0, y1, F + 2), [72, 72], [(110, ['plain', 'plain']), (64, ['vent', 'vent'])]); wall('front', (x1, y0, F + 2), [144], [(174, ['plain'])]); [eye((-178, y, T + 4.8)) for y in (-46, 46)]
    # who runs it: a tall cabinet before the post
    a0, a1, b0, b1, U = 4, 118, -146, -98, 236; house(a0, a1, b0, b1, U); roof(a0, a1, b0, b1, U, 1); wall('right', (a0, b0, F + 2), [114], [(60, ['plain']), (150, ['plain'])]); wall('left', (a1, b1, F + 2), [57, 57], [(150, ['door', 'door']), (60, ['plain', 'plain'])]); wall('front', (a1, b0, F + 2), [48], [(150, ['plain']), (60, ['vent'])]); wall('back', (a0, b1, F + 2), [48], [(150, ['plain']), (60, ['vent'])])
    c = (a0 + a1) / 2; desk((c + 14, b0 - 2.9, 150), 'right', 62, 42, 1); title('17', (a0 + 30, b0 - 3.4, 206), 'right', 40); strip((a0 + 3, b0 - 3.5, 181), (a1 - 3, b0 - 3.5, 181), 'right', 'LedGreen', 2.4); stop((a0 + 15, b0 - 2.8, 150), -pi / 2); plate_((c + 14, b0 - 2.9, 112), 'right', 20, 13, ('WILDWORKS', '17'), ('OIL WELL', ''), ('45 kW', '400 V'), ('50 Hz', 'No 17-0640')); sign((c, b0 - 3, 56), -pi / 2, 20)
    # the head of the well, its valves, the pipe that leaves on the right
    lathe((116, 0, F), [(34, 0), (34, 4), (20, 4), (20, 26), (31, 26), (31, 31), (31, 37), (18, 37), (18, 44)], S(K), 'z', 48); ring((116, 0, F + 37), 'z', 26, 12, b=1.8); lathe((116, 0, F + 40), [(15, 0), (20, 5), (20, 60), (15, 66)], S('panel'), 'z', 48); lathe((116, 0, F + 104), [(24, 0), (24, 5), (24, 10), (10, 11), (10, 26), (15, 27), (15, 38), (7, 40)], S(K), 'z', 40); ring((116, 0, F + 114), 'z', 20, 10, b=1.5)
    pipe([(130, 0, 62), (222, 0, 62)], 8, 'steel', 6, 28, False); port((230, 0, 62), (1, 0, 0), 16, 8, 'steel'); lathe((160, 0, 62), [(8, -13), (15, -13), (15, -9), (12, -7), (12, 7), (15, 9), (15, 13), (8, 13)], S(K), 'x', 36); lathe((160, 0, 72), [(6, 0), (6, 10), (2, 11), (2, 24)], S('steel'), 'z', 20); wheel((160, 0, 97), (0, 0, 1), 12, 'yellow'); soft(box((200, 0, 40), (10, 14, 32), S(K)), .8); wheel((116, -30, 98), (0, -1, 0), 10, 'red'); lathe((116, -18, 98), [(7, 0), (7, -5), (2, -6), (2, -12)], S('steel'), 'y', 20); gauge((137, 0, 112), 0, 6); lathe((133, 0, 112), [(2, 0), (2, 5)], S('copper'), 'x', 12)
    # keep out: the weights sweep here
    for s in (-1, 1): rail([(-130, s * 104), (-20, s * 104)], F + 1, 100, 'yellow')
    # what moves
    G('Body')
    for s in (-1, 1): soft(plate([(-104 - 24, 105), (-104 - 24, 127), (-84, 134), (-30, 128), (-30, 104), (-84, 98)], s * 66 - 5, s * 66 + 5, S('cast')), 1.); lathe((-84, s * 60, 116), [(15, 0), (15, s * 15), (9, s * 16)], S('cast'), 'y', 36); lathe((-116, s * 70, 116), [(6, 0), (6, s * 22)], S('steel'), 'y', 28); soft(plate([(-84 + 74 * cos(a), 116 + 74 * sin(a)) for a in [-1.05 + 2.1 * i / 20 for i in range(21)]] + [(-62, 146), (-62, 86)], min(s * 72, s * 80), max(s * 72, s * 80), S('panel')), 1.); tube([(-84 + 69 * cos(a), s * 80.6, 116 + 69 * sin(a)) for a in [-1.0 + 2. * i / 20 for i in range(21)]], 1.5, S('yellow'), 8); [bolt((x, s * 80, z), 'y', S('zinc'), 2.4, s) for x, z in ((-50, 100), (-50, 132), (-28, 116))]
    G('Crank', (-84, 0, 116)); G('Body')
    strut((-116, -92, 464), (-116, 92, 464), hbeam(15, 17, 2.2), S('panel')); lathe((-116, -11, 464), [(12, 0), (12, 22)], S('cast'), 'y', 32); [(soft(strut((-116, s * 86, 456), (-116, s * 86, 130), sq(9, 10), S('panel'), (1, 0, 0)), 1., 2), lathe((-116, s * 86 - 6, 116), [(11, 0), (12, 1), (12, 11), (11, 12)], S('cast'), 'y', 36), soft(box((-116, s * 86, 130), (14, 10, 12), S('cast')), .8), lathe((-116, s * 92, 116), [(6, 0), (6, s * 2)], S('zinc'), 'y', 6)) for s in (-1, 1)]; G('Arms', (-116, 0, 464)); G('Body')
    soft(strut((-126, 0, 506), (96, 0, 506), hbeam(30, 48, 3.6), S('panel')), .5); [plate([(x - 1.2, 484), (x + 1.2, 484), (x + 1.2, 528), (x - 1.2, 528)], -13.6, 13.6, S(K)) for x in (-104, -72, -36, 36, 72)]; soft(box((0, 0, 490), (34, 22, 14), S('cast')), 2, 2); lathe((0, -15, 504), [(10, 0), (10, 30)], S('cast'), 'y', 32); [soft(box((-116, s * 13, 474), (22, 6, 26), S('cast')), 1.) for s in (-1, 1)]
    for s in (-1, 1): soft(plate([(110 * cos(a), 504 + 110 * sin(a)) for a in [-.74 + 1.48 * i / 24 for i in range(25)]] + [(86, 566), (76, 522), (76, 486), (86, 442)], s * 12 - 1.4, s * 12 + 1.4, S('panel')), .4); title('17', (-20, s * 2.4, 506), 'right' if s < 0 else 'left', 26); strip((-96, s * 15.6, 531), (72, s * 15.6, 531), 'right' if s < 0 else 'left', 'Calm', 1.6)
    A_ = [-.74 + 1.48 * i / 24 for i in range(25)]; mesh([(r * cos(a), y, 504 + r * sin(a)) for a in A_ for r, y in ((110, -15), (114, -15), (114, 15), (110, 15))], [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(24) for j in range(4)] + [(0, 1, 2, 3), (96, 97, 98, 99)], S(K)); [tube([(115.4 * cos(a), y, 504 + 115.4 * sin(a)) for a in [.72 - .74 * i / 14 for i in range(15)]], 1.4, S('steel'), 8) for y in (-7, 7)]; [strut((90, -11, z), (90, 11, z), sq(6), S(K)) for z in (460, 548)]
    G('Beam', (0, 0, 504)); G('Body')
    lathe((116, 0, 150), [(3.4, 0), (3.4, 262), (2.4, 264)], S('bright'), 'z', 24); soft(box((116, 0, 402), (13, 28, 11), S('cast')), 1., 2); [(tube([(116, y, 406), (116, y, 506)], 1.4, S('steel'), 8), lathe((116, y, 407), [(3, 0), (3, 6), (2, 8)], S('zinc'), 'z', 16)) for y in (-7, 7)]; G('Rod', (116, 0, 0)); G('Body')
    strut((-54, -134, 23), (-54, -134, 98), sq(8), S(K), (1, 0, 0)); box((-54, -134, 24), (18, 14, 2), S(K)); soft(box((-54, -134, 111), (24, 14, 30), S('paint')), .8); bolts((-54, -141.1, 111), 'y', 19, 25, 2, 2, r=.7, s=-1); hose([(-54, -127, 100), (-54, -120, 84), (-60, -118, 50), (-66, -118, 24)], 1.8)
    service([(-66, -118, 26), (-66, -118, 12), (-212, -118, 12), (-212, 79, 12), (-212, 79, 380)], (0, -7, 0)); beacon((-142, -66, T + 5), 4)
    lights(Ready=('LedGreen', 'Panel1'), Run=('Tube',))
if __name__ == '__main__':
    [pane(*v) for k, v in PANES.items() if not works.only or k in works.only]
    bigworks.go()
