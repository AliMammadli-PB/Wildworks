"""The parts of the factory window (P): a steel plate, two round gauges, their needle and glass, and signal lamps, without any word or number.

Run: python Art/blender/panel.py OUT_FOLDER [part ...]; one unit is one pixel of a 1920 x 1080 screen, the pictures are twice that.
Colours as in the pack: steel 243036, ground 0B1114, copper F28A3C, green 5FD3A0, red E5533A."""
import bpy, sys, numpy as np
from math import sin, cos, pi, radians
from pathlib import Path
from mathutils import Vector
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); ONLY = sys.argv[2:]
def lin(h, k=1.): c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return tuple(k * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in c) + (1.,)
STEEL, GROUND, COPPER, GREEN, RED, AMBER, BONE = '2F3D45', '0B1216', 'F28A3C', '5FD3A0', 'E5533A', 'F5B23C', 'E6ECE8'
S = R = None
def fresh(w, h, spp=96, scale=2):
    global S, R
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; R = S.render; R.engine = 'CYCLES'; S.cycles.samples = spp; S.cycles.use_denoising = True; R.film_transparent = True
    R.resolution_x, R.resolution_y = int(w * scale), int(h * scale); S.view_settings.view_transform = 'Standard'; R.image_settings.color_mode = 'RGBA'; R.image_settings.color_depth = '8'
    c = bpy.data.cameras.new('cam'); c.type = 'ORTHO'; c.ortho_scale = max(w, h); c.clip_end = 5000; o = bpy.data.objects.new('cam', c); S.collection.objects.link(o); o.location = (0, 0, 2000); S.camera = o
    W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (.5, .56, .6, 1); W.node_tree.nodes['Background'].inputs[1].default_value = .55
    m = max(w, h)
    for name, at, size, power, tint in (('LGT_Key_Main', (-.45, .75, 1.), .7, 5.2, (.96, .98, 1)), ('LGT_Fill_Soft', (.9, -.5, .8), .8, 1.1, (.75, .87, 1))):
        l = bpy.data.lights.new(name, 'AREA'); l.size = size * m; l.energy = power * m * m; l.color = tint; o = bpy.data.objects.new(name, l); S.collection.objects.link(o); o.location = Vector(at) * m; o.rotation_euler = (-o.location).to_track_quat('-Z', 'Y').to_euler()
def metal(name, tint, rough=.42, metallic=.85, wear=0., grain=.35, edge=2.2):  # painted steel: a fine grain in the shine, paint gone on the edges
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Metallic'].default_value = metallic
    def node(kind, **k):
        n = t.nodes.new(kind)
        for a, v in k.items(): setattr(n, a, v)
        return n
    co = node('ShaderNodeTexCoord'); mp = node('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.012, .9, .9); no = node('ShaderNodeTexNoise'); no.inputs['Detail'].default_value = 6; t.links.new(co.outputs['Object'], mp.inputs[0]); t.links.new(mp.outputs[0], no.inputs['Vector'])   # brushed along the length
    big = node('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = .012; big.inputs['Detail'].default_value = 8; t.links.new(co.outputs['Object'], big.inputs['Vector'])
    r = node('ShaderNodeMapRange'); r.inputs['To Min'].default_value = rough - grain * .35; r.inputs['To Max'].default_value = rough + grain * .35; add = node('ShaderNodeMath', operation='ADD'); add.inputs[1].default_value = 0; mix = node('ShaderNodeMath', operation='MULTIPLY_ADD'); mix.inputs[1].default_value = .5
    t.links.new(no.outputs['Fac'], mix.inputs[0]); half = node('ShaderNodeMath', operation='MULTIPLY'); half.inputs[1].default_value = .5; t.links.new(big.outputs['Fac'], half.inputs[0]); t.links.new(half.outputs[0], mix.inputs[2]); t.links.new(mix.outputs[0], r.inputs['Value']); t.links.new(r.outputs[0], b.inputs['Roughness'])
    if wear:
        bv = node('ShaderNodeBevel', samples=6); bv.inputs['Radius'].default_value = edge; g = node('ShaderNodeNewGeometry'); d = node('ShaderNodeVectorMath', operation='DOT_PRODUCT'); t.links.new(bv.outputs[0], d.inputs[0]); t.links.new(g.outputs['Normal'], d.inputs[1])
        sc = node('ShaderNodeTexNoise'); sc.inputs['Scale'].default_value = .06; sc.inputs['Detail'].default_value = 10; t.links.new(co.outputs['Object'], sc.inputs['Vector'])
        on = node('ShaderNodeMapRange'); on.inputs['From Min'].default_value = .995; on.inputs['From Max'].default_value = .93; t.links.new(d.outputs['Value'], on.inputs['Value']); where = node('ShaderNodeMapRange'); where.inputs['From Min'].default_value = .47; where.inputs['From Max'].default_value = .6; t.links.new(sc.outputs['Fac'], where.inputs['Value'])
        k = node('ShaderNodeMath', operation='MULTIPLY'); t.links.new(on.outputs[0], k.inputs[0]); t.links.new(where.outputs[0], k.inputs[1]); k2 = node('ShaderNodeMath', operation='MULTIPLY'); k2.inputs[1].default_value = wear; t.links.new(k.outputs[0], k2.inputs[0])
        col = node('ShaderNodeMix', data_type='RGBA'); col.inputs['A'].default_value = lin(tint); col.inputs['B'].default_value = lin('8E9AA0'); t.links.new(k2.outputs[0], col.inputs['Factor']); t.links.new(col.outputs['Result'], b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value = lin(tint)
    return m
def flat(name, tint, rough=.7, glow=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = lin(tint); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = 0
    if glow: b.inputs['Emission Color'].default_value = lin(tint); b.inputs['Emission Strength'].default_value = glow
    return m
def obj(name, V, F, mat, bevel=0., seg=3, smooth=30):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], F); me.update(); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); me.materials.append(mat)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = radians(40); b.harden_normals = False
    me.polygons.foreach_set('use_smooth', [True] * len(F)); me.set_sharp_from_angle(angle=radians(smooth)); return o
def box(name, x0, y0, x1, y1, z0, z1, mat, bevel=0.):
    V = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; return obj(name, V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, bevel)
def frame(name, x0, y0, x1, y1, holes, z0, z1, mat, bevel):  # a plate with windows cut through it, all in one piece
    xs = sorted({x0, x1, *(v for h in holes for v in (h[0], h[2]))}); ys = sorted({y0, y1, *(v for h in holes for v in (h[1], h[3]))}); V, F, at = [], [], {}
    def v(x, y, z): return at.setdefault((x, y, z), len(at))
    cut = lambda i, j: any(h[0] <= xs[i] and xs[i + 1] <= h[2] and h[1] <= ys[j] and ys[j + 1] <= h[3] for h in holes)
    solid = lambda i, j: 0 <= i < len(xs) - 1 and 0 <= j < len(ys) - 1 and not cut(i, j)
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            if not solid(i, j): continue
            a, b, c, d = (xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1]); F.append([v(*p, z1) for p in (a, b, c, d)])
            for (p, q), n in (((a, b), (i, j - 1)), ((b, c), (i + 1, j)), ((c, d), (i, j + 1)), ((d, a), (i - 1, j))):
                if not solid(*n): F.append([v(*p, z0), v(*q, z0), v(*q, z1), v(*p, z1)])
    return obj(name, list(at), F, mat, bevel)
def lathe(name, line, mat, n=160, at=(0, 0)):  # line: radius and height, from the outside in
    V = [(at[0] + r * cos(2 * pi * k / n), at[1] + r * sin(2 * pi * k / n), z) for r, z in line for k in range(n)]; F = [(j * n + k, (j + 1) * n + k, (j + 1) * n + (k + 1) % n, j * n + (k + 1) % n) for j in range(len(line) - 1) for k in range(n)]
    F = [f[::-1] for f in F]; return obj(name, V, F, mat, smooth=34)
def screw(x, y, z, r, mat, dark, turn):
    lathe('screw', [(r * 1.18, z), (r * 1.18, z + .3), (r, z + .4), (r, z + r * .25), (r * .82, z + r * .45), (r * .4, z + r * .53), (.01, z + r * .55)], mat, 48, (x, y)); o = box('slot', -r * .86, -r * .13, r * .86, r * .13, z + r * .2, z + r * .57, dark); o.location = (x, y, 0); o.rotation_euler.z = radians(turn)
def draw(name): R.filepath = str(OUT / (name + '.png')); R.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True); print('DREW', name)

def window(w=700, h=520, top=104, rim=22):  # the plate behind all; only its corners and edges are used as they are, the middle is stretched
    fresh(w, h, 128); steel = metal('MAT_Steel_Dark', STEEL, .46, .6, wear=.55); ground = metal('MAT_Steel_Ground', GROUND, .62, .3, grain=.12); head = metal('MAT_Steel_Head', '1B2429', .5, .55, grain=.4); dark = flat('MAT_Dark', '05080A'); x, y = w / 2, h / 2
    band = (-x + rim, y - rim - 62, x - rim, y - rim); body = (-x + rim, -y + rim, x - rim, y - top)
    frame('frame', -x + 1, -y + 1, x - 1, y - 1, [band, body], -14, 12, steel, 2.6); box('head', *band[:2], *band[2:], -14, 2, head); box('ground', *body[:2], *body[2:], -14, -4, ground)
    box('line', -x + rim, y - top + 5, x - rim, y - top + 11, 10, 14.5, metal('MAT_Copper', COPPER, .36, .55, grain=.2), 1.2)
    for k, (a, b) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))): screw(a * (x - 11), b * (y - 11), 11.5, 5.4, metal('MAT_Screw', '55646B', .34, .95), dark, (28, -52, 74, 8)[k])
    draw('LedgerWindow')
def tile(name, w=240, h=160, look='plain'):  # a shallow tray; look: plain, lit (mouse on it), short (something is missing)
    fresh(w, h, 128); rim = {'plain': '27343A', 'lit': 'CFC6AE', 'short': RED}[look]; steel = metal('MAT_Tray', rim, .44, .5 if look != 'short' else .25, wear=.4 if look == 'plain' else 0); ground = metal('MAT_TrayGround', {'plain': '131B1F', 'lit': '1F2A30', 'short': '2A1512'}[look], .6, .3, grain=.15); x, y = w / 2, h / 2
    frame('tray', -x + 1, -y + 1, x - 1, y - 1, [(-x + 5, -y + 5, x - 5, y - 5)], -8, 5, steel, 1.5); box('ground', -x + 4, -y + 4, x - 4, y - 4, -8, -3, ground); draw(name)
SWEEP = 135.  # the scale runs from this many degrees left of the top to as many right of it
def gauge(name, zones, r=128):  # zones: from, to (0..1), colour
    fresh(2 * r, 2 * r, 160); steel = metal('MAT_Bezel', '7C8C94', .26, .95, grain=.2); face = flat('MAT_Face', '0C1114', .75); mark = flat('MAT_Mark', BONE, .6, .5)
    lathe('bezel', [(r - 2, -4), (r - 2, 6), (r - 4, 11), (r - 9, 13.5), (r - 13, 12), (r - 15, 7), (r - 16, 2), (r - 16.5, -6)], steel); lathe('face', [(r - 15, -5.5), (.01, -5.5)], face)
    def ring(a, b, r0, r1, z, mat, n=90):
        T = [radians(90 + SWEEP - 2 * SWEEP * (a + (b - a) * i / n)) for i in range(n + 1)]; V = [(q * cos(t), q * sin(t), z) for t in T for q in (r0, r1)]; obj('zone', V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)], mat)
    for a, b, c in zones: ring(a + .004, b - .004, r - 29, r - 20, -5.1, flat('MAT_Zone', c, .55, .55))
    for i in range(31):
        t = radians(90 + SWEEP - 2 * SWEEP * i / 30); big = i % 3 == 0; r0, r1, w = (r - 47, r - 32, 1.9) if big else (r - 39, r - 32, .9); u, n = np.array([cos(t), sin(t)]), np.array([-sin(t), cos(t)]); V = [(*(u * a + n * b), -5.0) for a, b in ((r0, -w), (r1, -w), (r1, w), (r0, w))]; obj('tick', V, [(0, 1, 2, 3)], mark)
    draw(name)
def needle(r=128):  # points up; turned round the middle of the picture
    fresh(2 * r, 2 * r, 160); m = metal('MAT_Needle', COPPER, .4, .15, grain=.1); b = metal('MAT_Hub', '5A6970', .28, .95, grain=.2); L = r - 32
    obj('needle', [(-3.2, -26, 0), (3.2, -26, 0), (1.0, L, 0), (-1.0, L, 0), (-3.2, -26, 4), (3.2, -26, 4), (1.0, L, 2), (-1.0, L, 2)], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, .5)
    lathe('hub', [(13, 1), (13, 7), (11.5, 9.5), (8, 10.5), (.01, 10.8)], b, 96); draw('LedgerNeedle')
def lamp(name, tint, on, r=24):
    fresh(2 * r, 2 * r, 192, 4); lathe('ring', [(r * .66, -1), (r * .66, 3), (r * .60, 4.6), (r * .53, 4.2), (r * .49, 1.2)], metal('MAT_Ring', '7C8C94', .26, .95, grain=.2), 96)
    g = flat('MAT_Lens', tint, .16)
    if on:  # brightest in the middle, where the filament is
        t = g.node_tree; b = t.nodes['Principled BSDF']; co = t.nodes.new('ShaderNodeTexCoord'); le = t.nodes.new('ShaderNodeVectorMath'); le.operation = 'LENGTH'; ra = t.nodes.new('ShaderNodeValToRGB'); mu = t.nodes.new('ShaderNodeMath'); mu.operation = 'DIVIDE'; mu.inputs[1].default_value = r * .5
        sep = t.nodes.new('ShaderNodeVectorMath'); sep.operation = 'MULTIPLY'; sep.inputs[1].default_value = (1, 1, 0); t.links.new(co.outputs['Object'], sep.inputs[0]); t.links.new(sep.outputs[0], le.inputs[0]); t.links.new(le.outputs['Value'], mu.inputs[0]); t.links.new(mu.outputs[0], ra.inputs[0]); c = np.array(lin(tint)[:3]); e = ra.color_ramp.elements
        e[0].position, e[1].position = 0, 1; e[0].color = (*np.minimum(c * 1.05 + .22, 1), 1); e[1].color = (*(c * .30), 1); mid = e.new(.55); mid.color = (*(c * .9), 1); t.links.new(ra.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.
    lathe('lens', [(r * .5, 1), (r * .46, 3.4), (r * .36, 5.6), (r * .2, 7), (.01, 7.4)], g, 96); draw(name)
    if on:  # its shine on the plate round it
        from PIL import Image; p = OUT / (name + '.png'); a = np.asarray(Image.open(p).convert('RGBA')).astype(float) / 255; n = a.shape[0]; y, x = np.mgrid[:n, :n]; d = np.hypot(x - n / 2 + .5, y - n / 2 + .5) / (n / 2); halo = np.clip(1 - (d - .5) / .5, 0, 1) ** 2.4 * .55 * (d > .3); A = a[..., 3]; out = A + halo * (1 - A); rgb = (a[..., :3] * A[..., None] + np.array([int(tint[i:i + 2], 16) / 255 for i in (0, 2, 4)]) * (halo * (1 - A))[..., None]) / np.maximum(out, 1e-6)[..., None]; Image.fromarray((np.dstack([rgb, out]).clip(0, 1) * 255 + .5).astype(np.uint8)).save(p)

def shape(P, z0, z1, mat, bevel=2.2, holes=()):  # an outline cut from thick board
    c = bpy.data.curves.new('sign', 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'
    for line in (P, *holes): s = c.splines.new('POLY'); s.points.add(len(line) - 1); s.use_cyclic_u = True; s.points.foreach_set('co', [v for x, y in line for v in (x, y, 0, 1)])
    c.extrude = (z1 - z0) / 2 - bevel; c.bevel_depth = bevel; c.offset = -bevel; c.bevel_resolution = 3; o = bpy.data.objects.new('sign', c); S.collection.objects.link(o); o.location.z = (z0 + z1) / 2; c.materials.append(mat); return o
def round_(r, n=64, x=0, y=0, a=0, b=360): return [(x + r * cos(radians(a + (b - a) * i / n)), y + r * sin(radians(a + (b - a) * i / n))) for i in range(n if b - a >= 360 else n + 1)]
def sign(name):  # in the manner of the pack's signs: bone and copper, thick, seen a little from above
    fresh(128, 128, 128); bone, copper, dark = flat('MAT_Bone', 'D8CCB4', .6), flat('MAT_CopperPaint', 'F58A3A', .55), flat('MAT_DarkPaint', '2B3439', .6); cam = S.camera; cam.rotation_euler = (radians(12), radians(-5), 0); cam.location = Vector((0, 0, 0)) - (cam.rotation_euler.to_matrix() @ Vector((0, 0, -1))) * 2000
    if name == 'Bolt': shape([(10, 54), (-30, -6), (-4, -6), (-14, -54), (32, 10), (5, 10), (24, 54)], 0, 18, copper, 2.6)
    if name == 'Gear':
        P = [(r * cos(radians(a)), r * sin(radians(a))) for k in range(8) for r, a in ((38, 45 * k - 15), (51, 45 * k - 9), (51, 45 * k + 9), (38, 45 * k + 15))]; shape(P, 0, 18, bone, 2.4, [round_(17)[::-1]]); shape(round_(27), 4, 24, copper, 2.2, [round_(17)[::-1]])
    if name == 'Leaf':
        L = [(-40 + 88 * t + 0 * t, 0) for t in np.linspace(0, 1, 24)]; w = lambda t: 32 * sin(pi * t ** .8) ** .9; axis = np.array([cos(radians(48)), sin(radians(48))]); n = np.array([-axis[1], axis[0]]); T = np.linspace(.001, .999, 40); up = [tuple(axis * (-46 + 98 * t) + n * w(t)) for t in T]; dn = [tuple(axis * (-46 + 98 * t) - n * w(t)) for t in T[::-1]]; shape(up + dn, 0, 14, bone, 2.4)
        shape([tuple(axis * a + n * b) for a, b in ((-62, -3), (34, -1.2), (34, 1.2), (-62, 3))], 10, 20, copper, 1.1)
        for a, s in ((-18, 1), (4, 1), (-18, -1), (4, -1)): shape([tuple(axis * (a + u) + n * (s * v)) for u, v in ((0, 0), (15, 17), (18, 15), (6, 0))], 10, 18, copper, .9)
    if name == 'Flag': shape([(-34, -56), (-26, -56), (-26, 54), (-34, 54)], 0, 12, bone, 2); shape([(-26, 50), (42, 44), (24, 22), (42, 2), (-26, 6)], 2, 16, copper, 2.4)
    if name == 'Radio':
        shape([(-50, -42), (50, -42), (50, 20), (-50, 20)], 0, 20, bone, 3); shape(round_(20, x=-20, y=-11), 18, 24, copper, 1.6); shape(round_(11, x=-20, y=-11), 22, 27, dark, 1.2); shape([(12, 2), (42, 2), (42, 10), (12, 10)], 17, 23, dark, 1); shape(round_(7, x=20, y=-20), 17, 25, copper, 1.4); shape(round_(7, x=38, y=-20), 17, 25, copper, 1.4); shape([(28, 20), (33, 20), (48, 54), (43, 56)], 4, 12, dark, 1.4)
    if name == 'Note':
        shape([(-34, -52), (34, -52), (34, 34), (16, 52), (-34, 52)], 0, 12, bone, 2.2); shape([(16, 52), (34, 34), (16, 34)], 8, 18, copper, 1.2)
        for y, w in ((14, 44), (0, 44), (-14, 44), (-28, 26)): shape([(-22, y), (-22 + w, y), (-22 + w, y + 5), (-22, y + 5)], 10, 15, dark, .8)
    if name == 'Gift':
        shape([(-42, -50), (42, -50), (42, 14), (-42, 14)], 0, 22, bone, 2.6); shape([(-48, 12), (48, 12), (48, 32), (-48, 32)], 0, 27, bone, 2.6); shape([(-8, -50), (8, -50), (8, 32), (-8, 32)], 14, 31, copper, 1.6)
        for s in (-1, 1): shape([(s * x, y) for x, y in ((2, 32), (30, 36), (36, 50), (22, 56), (6, 44))][::s], 6, 20, copper, 2.2)
    if name == 'Money': # a note, and coins before it
        shape([(-56, -16), (50, -16), (50, 44), (-56, 44)], 0, 8, bone, 1.8); shape([(-49, -9), (43, -9), (43, 37), (-49, 37)], 7, 10, dark, .6, [[(-45, -5), (-45, 33), (39, 33), (39, -5)]]); shape(round_(14, x=-14, y=14), 7, 11, copper, .9)
        for x, y, z in ((4, -34, 10), (34, -26, 19)): shape(round_(24, x=x, y=y), z, z + 9, copper, 2, [round_(17, x=x, y=y)[::-1]]); shape(round_(18, x=x, y=y), z, z + 6, copper, 1); shape([(x - 3, y - 9), (x + 3, y - 9), (x + 3, y + 9), (x - 3, y + 9)], z + 4, z + 10, bone, .7)
    draw('LedgerSign' + name)

if __name__ == '__main__':
    parts = {'window': window, 'tile': lambda: tile('LedgerTile'), 'lit': lambda: tile('LedgerTileLit', look='lit'), 'short': lambda: tile('LedgerTileShort', look='short'),
             'load': lambda: gauge('LedgerDialLoad', ((0, .5334, GREEN), (.5334, .6667, AMBER), (.6667, 1, RED))), 'part': lambda: gauge('LedgerDialPart', ((0, .35, RED), (.35, .7, AMBER), (.7, 1, GREEN))), 'needle': needle,
             'green': lambda: lamp('LedgerLampGreen', '39E08E', True), 'amber': lambda: lamp('LedgerLampAmber', 'FF9A2E', True), 'red': lambda: lamp('LedgerLampRed', 'FF3B24', True), 'off': lambda: lamp('LedgerLampOff', '39454B', False), **{'sign' + n: lambda n=n: sign(n) for n in ('Bolt', 'Gear', 'Leaf', 'Flag', 'Radio', 'Note', 'Gift', 'Money')}}
    for k, f in parts.items():
        if not ONLY or k in ONLY: f()
