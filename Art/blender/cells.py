"""The accumulators, of the same parts as the machines of works.py: jars on a rack, tied by copper, over them the cabinet that turns their current into the net's.
  blender -b -P Art/blender/cells.py [-- names]       Writes Art/genesis/works/GX_<Name>.glb; then Tools/works_import.py
They stand where Battery (power.py) and BatteryS (farm.py) stood, no larger. The post with the plug stands at y 67 (BatteryS: 56), their own cable goes to it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from plant import *
pieces.clear()

def words(t, at, yaw, h, mat='ink'): # painted letters, h tall, looking along +X before the yaw
    c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = h * .0138; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.resolution_u = 2; o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o); q = len(parts); mesh([(0, v.co.x * 100, v.co.y * 100) for v in me.vertices], [tuple(p.vertices) for p in me.polygons], S(mat)); set_down(q, at, yaw)
def dial(at, yaw, r, unit, top, v): # a round instrument: a turned rim, a scale with its numbers, a hand, a spot of light on the glass. v: where it stands, 0 to 1
    q = len(parts); A = lambda k: pi * (1.2 - 1.4 * k); lathe((0, 0, 0), [(r * 1.12, 0), (r * 1.12, 1.2), (r * 1.06, 2.2), (r * .97, 2.4), (r * .95, .6)], S('dark'), 'x', 40); lathe((.8, 0, 0), [(r * .97, 0), (r * .97, .15)], S('white'), 'x', 40)
    for i in range(21): a = A(i / 20); b = i % 5 == 0; box((1.0, r * (.80 if b else .84) * cos(a), r * (.80 if b else .84) * sin(a)), (.1, r * (.17 if b else .09), r * (.045 if b else .025)), S('ink'), (a, 0, 0))
    for i in range(5): a = A(i / 4); words(str(round(top * i / 4)), (1.05, r * .56 * cos(a), r * .56 * sin(a)), 0, r * .20)
    words(unit, (1.05, 0, -r * .46), 0, r * .30); a = A(v); box((1.25, r * .30 * cos(a), r * .30 * sin(a)), (.12, r * .86, r * .05), S('red'), (a, 0, 0)); lathe((1.1, 0, 0), [(r * .11, 0), (r * .11, .6), (r * .07, .8)], S('ink'), 'x', 14)
    for s in (-1, 1): bolt((.2, s * r * 1.05, -r * 1.05), 'x', S('zinc'), .5)
    set_down(q, at, yaw)
def lug(at, way, w=3.): # the end of a cable on its post: a crimped eye under a nut
    at, d = Vector(at), Vector(way).normalized(); lathe(at, [(w * .62, 0), (w * .62, .5)], S('copper'), 'z', 14); lathe(at + Vector((0, 0, .5)), [(w * .42, 0), (w * .42, .9)], S('zinc'), 'z', 6); strut(at + d * w * .4 + Vector((0, 0, .25)), at + d * w * 1.5 + Vector((0, 0, .25)), sq(w * .6, .5), S('copper'))

def rack(W, D, H, floors, nx, pitch, jx, row, jar, frame, top, mat, volts, face): # jar: its size; floors: where the shelves lie; face: what the front of the cabinet carries
    jw, jd, jh = jar; C = H - 22; leg = 6 if W < 70 else 8
    for x in (-1, 1):
        for y in (-1, 1):
            strut((x * W, y * D, 1.6), (x * W, y * D, H), [(u * -x, v * -y) for u, v in angle(leg, .7)][::1 if x * y > 0 else -1], S(frame), (0, 1, 0)); soft(box((x * (W - 4), y * (D - 4), .8), (13, 13, 1.6), S('zinc')), .3); bolt((x * (W - 1), y * (D - 8.5), 1.6), 'z', S('zinc'), 1.3); bolt((x * (W - 8.5), y * (D - 1), 1.6), 'z', S('zinc'), 1.3)
    for x in (-1, 1): # a cross of flats in either end
        for s in (-1, 1): strut((x * (W + .5 + .4 * s), -s * (D - 2), floors[0] + 4), (x * (W + .5 + .4 * s), s * (D - 2), H - 46), sq(3, .5), S('zinc'), (1, 0, 0))
        bolt((x * (W + 1.2), 0, (floors[0] + H - 42) / 2), 'x', S('zinc'), 1., x)
    tops = []
    for k, z in enumerate(floors):
        for y in (-1, 1): strut((-W + .7, y * (D - .8), z), (W - .7, y * (D - .8), z), channel(7, 2.2, .6), S(frame), (0, y, 0)); [bolt((x * (W - 3), y * (D + .3), z), 'y', S('zinc'), .9, y) for x in (-1, 1)]
        n = 2 * nx - 1; [box((-W + 8 + i * (2 * W - 16) / (n - 1), 0, z + 3.2), (7, 2 * D - 3, 1.2), S('wood2')) for i in range(n)]
        for r in (-1, 1):
            for i in range(nx):
                x, y, b = jx + i * pitch, r * row, z + 3.8; T = b + jh + 3.4
                soft(box((x, y, b + jh / 2), (jw, jd, jh), S(mat)), 1.3, 2); soft(box((x, y, b + jh + 1.5), (jw + .8, jd + .8, 3.2), S('black')), .8); [box((x + j * jw * .23, y + r * (jd / 2 + .15), b + jh * .5), (.9, .7, jh * .86), S(mat)) for j in (-2, 2)]   # ribs down its front
                f, yaw = y + r * (jd / 2 + .04), r * pi / 2; box((x, f, b + jh * .47), (jw * .74, .24, jh * .34), S('strip')); [words(t, (x, f + r * .16, b + jh * h), yaw, jh * g) for t, h, g in ((volts[0], .57, .085), (volts[1], .46, .085), ('%02d' % (1 + i + nx * (2 * k + (r > 0))), .35, .07))]
                [box((x + jw * .30, f, b + jh * h), (jw * .20, .3, .35), S('ink')) for h in (.76, .88)]; box((x, f - r * .02, b + jh * .82), (jw * .93, .14, .3), S('ink'))   # between these two marks the acid has to stand
                for s in (-1, 1):
                    p = (x + s * jw * .30, y, T); lathe((p[0], p[1], T - .6), [(2.2, 0), (2.2, 2.6), (1.5, 2.8), (1.5, 4.4)], S('red' if s > 0 else 'ink'), 'z', 14); words('+' if s > 0 else '-', (p[0], f + r * .42, b + jh + 1.6), yaw, 3.2, 'white')
                lathe((x, y, T - .4), [(2.4, 0), (2.4, 1.6), (1.6, 2.4)], S('yellow'), 'z', 12)
                if i < nx - 1: box((x + pitch / 2, y, T + 3.6), (pitch - 2 * jw * .30 + 3.4, 2.8, .8), S('copper')); [lathe((x + jw * .30 if s < 0 else x + pitch - jw * .30, y, T + 4), [(1.3, 0), (1.3, 1)], S('zinc'), 'z', 6) for s in (-1, 1)]
        x0, x1, T = jx - jw * .30, jx + (nx - 1) * pitch + jw * .30, z + 3.8 + jh + 3.4 + 3.8; tops.append((x0, x1, T)); xa = -W + leg + 1.5
        [lug((x0, s * row, T), (-1, 0, .3)) for s in (-1, 1)]; hose([(x0 - 3.6, -row, T + .6), (min(x0 - 5.5, xa), -row + 4, T + 2), (min(x0 - 5.5, xa), row - 4, T + 2), (x0 - 3.6, row, T + .6)], 1.3, 'black', 8, False)
    x0, x1, T = tops[0]; E = W + 2.8   # floor to floor by the open end, between its two side rails
    for (_, xe, lo), (_, _, hi) in zip(tops, tops[1:]): [lug((xe, row, t), (1, 0, .2)) for t in (lo, hi)]; hose([(xe + 3.6, row, lo + .5), (E - 1.6, row, lo + 1.5), (E, row, lo + 7), (E, row, hi - 7), (E - 1.6, row, hi + 1.5), (xe + 3.6, row, hi + .5)], 1.4, 'black', 8, False)
    for y, t in ((-row, tops[0][2] if len(tops) % 2 == 0 else tops[0][2]), ): lug((x1, y, t), (1, 0, .2)); hose([(x1 + 3.6, y, t + .5), (E - 1.6, y, t + 1.5), (E, y, t + 8), (E, y, C - 32), (E - 6, y, C - 25), (E - 8, y, C - 19)], 1.6, 'black', 8, False); lathe((E - 8, y, C - 23), [(2.8, 0), (2.8, 3.4)], S('black'), 'z', 12)
    y, t = -row, tops[-1][2]; lug((x1, y + 0, t), (1, .8, .2)); hose([(x1 + 3, y + 2.6, t + .5), (W - 5, y + 7, t + 3), (W - 7, y + 9, C - 19)], 1.6, 'red', 8, False); lathe((W - 7, y + 9, C - 23), [(2.8, 0), (2.8, 3.4)], S('black'), 'z', 12)
    # the cabinet
    soft(box((0, 0, C), (2 * W + 6, 2 * D + 6, 40), S('paint')), 1.2, 2); soft(box((0, 0, H + .4), (2 * W + 12, 2 * D + 14, 2.4), S(top)), .7); [slats((s * (W + 3.1), 0, C), 0 if s > 0 else pi, D * 1.5, 27, 7, 'dark') for s in (-1, 1)]
    for s in (-1, 1):
        q = len(parts); F = D + 3; box((F + .05, 0, C), (.5, 2 * W - 3, 36), S('ink')); soft(box((F + .7, 0, C), (1.3, 2 * W - 4, 35), S('paint')), .4); [lathe((F + .9, y, C - 17), [(1., 0), (1., 5)], S('zinc'), 'z', 8) for y in (-W + 8, W - 8)]; [bolt((F + 1.3, y, C + z), 'x', S('zinc'), .8) for y in (-W + 5, 0, W - 5) for z in (-14.5, 14.5)]; face(F + 1.35, C); set_down(q, (0, 0, 0), s * pi / 2)
    for y in (-14, 14) if W < 70 else (-20, 20): lathe((0, y, H + 1.4), [(4.2, 0), (4.2, 1), (3, 2.2), (3, 4)], S('zinc'), 'z', 16); [lathe((0, y, H + 5 + 3.6 * i), [(2.2, 0), (5.2, .5), (5.4, 1.4), (2.8, 3.)], S('red'), 'z', 20) for i in range(3)]; lathe((0, y, H + 15.6), [(2.4, 0), (2.4, .8), (1.2, 1), (1.2, 3)], S('zinc'), 'z', 12)
    lathe((0, D + 3, C - 12), [(3, 0), (3, 3)], S('black'), 'y', 14)   # its own cable, to the post with the plug

def plain(F, C):
    dial((F, -36, C + 3), 0, 7.4, 'V', 60, .80); dial((F, -16, C + 3), 0, 7.4, 'A', 200, .42); [lens((F, 3 + i * 8, C + 7), 0, 1.9, m, l) for i, (m, l) in enumerate((('green', 'LedGreen'), ('yellow', None), ('red', None)))]; tag((F, 11, C - 7), 0, 15, 8)
    soft(box((F + .6, 37, C + 1), (1.4, 13, 26), S('black')), .4); box((F + 1.6, 37, C + 2), (.4, 4, 17), S('ink')); soft(box((F + 3.6, 37, C + 6), (5, 3.4, 9), S('red')), .8); words('1', (F + 1.5, 41, C + 9), 0, 3, 'white'); words('0', (F + 1.5, 41, C - 5), 0, 3, 'white'); sign((F, 24.5, C - 7), 0, 7)
def sulfur(F, C):
    dial((F, -66, C + 1), 0, 9.5, 'V', 180, .80); dial((F, -42, C + 1), 0, 9.5, 'A', 600, .42); q = len(parts); soft(box((F + .4, 0, 0), (.9, 24, 24), S('ink')), .3); soft(box((F + .8, 0, 0), (.9, 22, 22), S('sign')), .3); [o.data.transform(Matrix.Translation((0, 0, C * .01)) @ Matrix.Rotation(pi / 4, 4, 'X')) for o in parts[q:]]; words('S', (F + 1.35, 0, C), 0, 16)
    [lens((F, 27 + i * 9, C + 8), 0, 2.2, m, l) for i, (m, l) in enumerate((('green', 'LedGreen'), ('yellow', None), ('red', None)))]; tag((F, 36, C - 7), 0, 18, 9); soft(box((F + .6, 68, C), (1.4, 15, 29), S('black')), .4); box((F + 1.6, 68, C + 1), (.4, 5, 19), S('ink')); soft(box((F + 3.8, 68, C + 6), (5.4, 4, 11), S('red')), .8); words('1', (F + 1.5, 73, C + 10), 0, 3.4, 'white'); words('0', (F + 1.5, 73, C - 8), 0, 3.4, 'white')

@piece('Battery')
def f(): rack(58, 30, 168, (16, 72), 5, 22.5, -45, 14, (19.6, 24, 29), 'blue', 'blue', 'jar', ('2 V', '800 Ah'), plain); tube([(0, 35, 134)] + arc((0, 41, 134), (0, 50, 130), (0, 52, 118), 6) + arc((0, 54, 106), (0, 58, 98), (0, 64, 103), 6), 1.7, S('black'), 9)
@piece('BatteryS')
def f(): rack(92, 44, 222, (14, 70, 126), 6, 30, -75, 21, (27, 36, 33), 'blue', 'yellow', 'jarsulfur', ('2 V', '2400 Ah'), sulfur); tube([(0, 45, 188)] + arc((0, 48, 188), (0, 50.8, 187.6), (0, 50.8, 181), 5) + arc((0, 50.8, 112), (0, 50.8, 104), (0, 53.6, 103), 5), 1.7, S('black'), 9)

if __name__ == '__main__': go()
