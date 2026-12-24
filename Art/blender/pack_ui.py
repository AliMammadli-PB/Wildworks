"""The windows of the pack, the crafting, the chest and the kiln, modelled and rendered: Art/genesis/pack/Icon_Pack<piece>.png, brought in by Tools/interface_import.py.
Everything lies flat on the XY plane and is seen from straight above; one Blender unit is 100 units of the 1080-high screen, two pixels to a unit.
  python Art/blender/pack_ui.py                 all pieces      (python with bpy, or blender -b -P ... --)
  python Art/blender/pack_ui.py Window Slot     just these
The pieces called nine() below are cut in nine by the game, so their middle is plain and their borders keep their width."""
import math, pathlib, sys
import bpy
from mathutils import Vector
OUT = pathlib.Path(__file__).resolve().parents[1] / 'genesis/pack'
U = .01
sc = None

def start(samples=48):
    global sc, IRON, DARK, FLOOR, EMBER, HOT, CREAM, RED, LEATHER, WOOD, GLOW
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .03
    sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.color_mode = 'RGBA'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.62, .8, .95, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .32
    IRON = steel('Iron', (.026, .043, .052), .45, .42, wear=(.17, .22, .24)); DARK = steel('Dark', (.0065, .012, .016), .0, .7, wear=(.06, .085, .095))
    FLOOR = steel('Floor', (.0045, .0085, .0115), .0, .9, wear=None); EMBER = steel('Ember', (.90, .25, .035), .0, .6, wear=(1, .42, .14), glow=.22); HOT = steel('Hot', (.12, .036, .010), .0, .7, wear=None)
    CREAM = steel('Cream', (.76, .62, .44), .0, .6, wear=(1, .93, .78)); RED = steel('Red', (.62, .055, .03), .0, .4, wear=(1, .2, .1))
    LEATHER = steel('Leather', (.17, .062, .025), .0, .6, wear=(.3, .13, .06)); WOOD = steel('Wood', (.42, .25, .12), .0, .6, wear=(.62, .42, .22))
    GLOW = bpy.data.materials.new('Glow'); GLOW.use_nodes = True; b = GLOW.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (1, .3, .04, 1); b.inputs['Emission Strength'].default_value = 2.2; b.inputs['Base Color'].default_value = (1, .3, .04, 1)

def steel(name, tint, metal, rough, wear, glow=0):   # paint that has gone at the edges, with a grain one feels more than sees
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; L = t.links.new
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    b.inputs['Base Color'].default_value = (*tint, 1); b.inputs['Emission Color'].default_value = (*tint, 1); b.inputs['Emission Strength'].default_value = glow
    if not wear: b.inputs['Specular IOR Level'].default_value = .12; return m   # the wide floors stay plain, which also renders much sooner
    geo, bev = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeBevel'); bev.inputs['Radius'].default_value = .022; bev.samples = 6
    dot = t.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; L(bev.outputs[0], dot.inputs[0]); L(geo.outputs['Normal'], dot.inputs[1])
    co = t.nodes.new('ShaderNodeTexCoord'); n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 9; n.inputs['Detail'].default_value = 8; L(co.outputs['Object'], n.inputs['Vector'])
    edge = t.nodes.new('ShaderNodeMapRange'); edge.inputs['From Min'].default_value = .985; edge.inputs['From Max'].default_value = .86; L(dot.outputs['Value'], edge.inputs['Value'])
    rub = t.nodes.new('ShaderNodeMath'); rub.operation = 'MULTIPLY'; rub.use_clamp = True; L(edge.outputs[0], rub.inputs[0]); L(n.outputs['Fac'], rub.inputs[1])
    mix = t.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs[6].default_value = (*tint, 1); mix.inputs[7].default_value = (*wear, 1); L(rub.outputs[0], mix.inputs[0]); L(mix.outputs[2], b.inputs['Base Color'])
    bump = t.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .05; bump.inputs['Distance'].default_value = .02; fine = t.nodes.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 60; L(co.outputs['Object'], fine.inputs['Vector']); L(fine.outputs['Fac'], bump.inputs['Height']); L(bump.outputs[0], b.inputs['Normal'])
    return m

def link(o, mat):
    mat = globals()[mat] if isinstance(mat, str) else mat; sc.collection.objects.link(o); o.data.materials.append(mat); return o
def round_rect(x0, y0, x1, y1, r, n=8):
    r = min(r, (x1 - x0) / 2 - .01, (y1 - y0) / 2 - .01)
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)) for a in [math.radians(a0 + 90 * i / n) for i in range(n + 1)]] if r > 0 else [(x1, y1), (x0, y1), (x0, y0), (x1, y0)]
def plate(x0, y0, x1, y1, r): return round_rect(x0, y0, x1, y1, r * .4)   # nearly sharp corners, as the windows have always had
def shape(mat, rings, z=0, thick=.05, bevel=.02, k=U, flat=True):
    """A flat piece: its outline and its holes, thick from z upwards, its edges rounded."""
    c = bpy.data.curves.new('s', 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = max(0, thick / 2 - bevel); c.bevel_depth = bevel; c.bevel_resolution = 3; c.offset = -bevel
    for ring in rings:
        s = c.splines.new('POLY'); s.points.add(len(ring) - 1); s.use_cyclic_u = True
        for p, (x, y) in zip(s.points, ring): p.co = (x * k, (-y if flat else y) * k, 0, 1)
    o = bpy.data.objects.new('s', c); o.location.z = z + thick / 2; return link(o, mat)
def mesh(op, mat, at=(0, 0, 0), turn=(0, 0, 0), size=(1, 1, 1), **kw):
    getattr(bpy.ops.mesh, op)(location=at, rotation=[math.radians(a) for a in turn], **kw); o = bpy.context.object; o.scale = size; o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o
def screw(x, y, z, turn):
    mesh('primitive_cylinder_add', IRON, (x * U, -y * U, z), radius=.065, depth=.05, vertices=40); o = mesh('primitive_cube_add', FLOOR, (x * U, -y * U, z + .024), (0, 0, turn), (.05, .008, .006))
def sun(way, power, angle, tint=(1, 1, 1)):
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); l.data.energy = power; l.data.angle = angle; l.data.color = tint; l.rotation_euler = Vector(way).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(l)
def shoot(name, wide, high, scale=2, mid=None, soft=False):
    sun((-.75, .95, .8), 2.1, .2, (1, .94, .86)); sun((.9, -.3, .5), .5, .8, (.5, .75, 1))
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.data.type = 'ORTHO'; c.data.ortho_scale = max(wide, high) * U
    c.location = ((mid or (wide / 2, high / 2))[0] * U, -(mid or (wide / 2, high / 2))[1] * U, 20)
    sc.render.resolution_x, sc.render.resolution_y = int(wide * scale), int(high * scale); sc.render.filepath = str(OUT / f'Icon_Pack{name}.png'); bpy.ops.render.render(write_still=True)

# ---- the windows, 1700 x 860. holes: the panels that lie deeper, the header is one of them
def window(name, columns):
    start(20)
    shape(FLOOR, [plate(4, 4, 1696, 856, 14)], 0, .04)
    shape(IRON, [plate(0, 0, 1700, 860, 16)] + [plate(x0, 84, x1, 846, 9) for x0, x1 in columns] + [plate(14, 12, 1686, 64, 8)], .04, .13, .03)
    shape(DARK, [plate(16, 14, 1684, 62, 7)], .02, .05, .01)
    shape(EMBER, [plate(14, 70, 1686, 76, 3)], .155, .03, .01)
    for x, y, turn in ((11, 11, 40), (1689, 11, 15), (11, 849, 70), (1689, 849, 25)): screw(x, y, .175, turn)
    shoot(name, 1700, 860, 1.5)
def nine(name, body, wide=160, high=160, extra=None, samples=64):
    start(samples); body(wide, high); shoot(name, wide, high)
def slot(ring, floor, line=None):
    def make(w, h):
        shape(floor, [plate(3, 3, w - 3, h - 3, 9)], 0, .03, .01)
        shape(ring, [plate(0, 0, w, h, 11), plate(5, 5, w - 5, h - 5, 8)], .0, .12, .02)
        if line: shape(line, [plate(1.5, 1.5, w - 1.5, h - 1.5, 10), plate(4.5, 4.5, w - 4.5, h - 4.5, 8)], .115, .02, .006)
    return make
def key(face, rim=None):
    def make(w, h):
        shape(FLOOR, [plate(0, 0, w, h, 12)], 0, .03, .01)
        shape(face, [plate(4, 4, w - 4, h - 4, 10)], .02, .16, .045)
        if rim: shape(rim, [plate(8, 8, w - 8, h - 8, 7), plate(10.5, 10.5, w - 10.5, h - 10.5, 6)], .17, .02, .006)
    return make
def tag(face):
    return lambda w, h: shape(face, [plate(1, 1, w - 1, h - 1, 5)], 0, .08, .025)
def menu(w, h):
    shape(DARK, [plate(1, 1, w - 1, h - 1, 13)], 0, .06, .02)
    shape(IRON, [plate(0, 0, w, h, 14), plate(7, 7, w - 7, h - 7, 9)], .02, .13, .03)
    shape(EMBER, [plate(7, 7, w - 7, h - 7, 9), plate(9.5, 9.5, w - 9.5, h - 9.5, 8)], .06, .04, .008)
def groove(w, h):
    shape(FLOOR, [round_rect(2, 2, w - 2, h - 2, h / 2 - 2)], 0, .02, .005); shape(IRON, [round_rect(0, 0, w, h, h / 2), round_rect(4, 4, w - 4, h - 4, h / 2 - 4)], 0, .09, .018)
def knob(w, h):
    mesh('primitive_cylinder_add', DARK, (w / 2 * U, -h / 2 * U, .05), radius=.225, depth=.1, vertices=64)
    o = mesh('primitive_cylinder_add', CREAM, (w / 2 * U, -h / 2 * U, .14), radius=.19, depth=.16, vertices=64); m = o.modifiers.new('b', 'BEVEL'); m.width = .05; m.segments = 4; m.limit_method = 'ANGLE'
    for i in (-5, 0, 5): shape(EMBER, [round_rect(w / 2 + i - 1.2, h / 2 - 8, w / 2 + i + 1.2, h / 2 + 8, 1)], .215, .02, .004)

# ---- the signs. Drawn from the front in a square from -1 to 1, y upwards, then tipped a little so that their sides are seen
def cut(mat, *rings, z=0, thick=.3, bevel=.05): return shape(mat, rings, z, thick, bevel, 1, False)
def bar(mat, a, b, wide, z=0, thick=.3, bevel=.05):
    a, b = Vector(a), Vector(b); n = (b - a).normalized(); s = Vector((-n.y, n.x)) * wide / 2; return cut(mat, [tuple(p) for p in (a + s, a - s, b - s, b + s)], z=z, thick=thick, bevel=bevel)
def disc(x, y, r, n=40): return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
def rr(x0, y0, x1, y1, r): return round_rect(x0, y0, x1, y1, r)
def book():
    cut(EMBER, rr(-.95, -.62, .95, .55, .08), thick=.12)
    for s in (-1, 1): cut(CREAM, [(s * x, y) for x, y in ((.03, -.5), (.3, -.42), (.86, -.5), (.86, .62), (.3, .7), (.03, .6))][::s], z=.1, thick=.18)
    for y in (.0, -.16, -.32): bar(DARK, (.18, y), (.7, y), .05, .27, .04, .01)
    for y in (-.16, -.32): bar(DARK, (-.7, y), (-.18, y), .05, .27, .04, .01)
    cut(EMBER, [(-.44, .02), (-.62, .16), (-.58, .34), (-.47, .28), (-.42, .54), (-.26, .3), (-.26, .12)], z=.27, thick=.05, bevel=.01); bar(DARK, (.26, .12), (.55, .46), .07, .27, .05, .01); cut(DARK, [(.4, .5), (.55, .56), (.68, .4), (.56, .26)], z=.29, thick=.05, bevel=.01)
def anvil():
    cut(CREAM, [(-.92, .02), (-.5, -.22), (-.3, -.22), (-.2, -.5), (-.46, -.62), (-.46, -.85), (.56, -.85), (.56, -.62), (.3, -.5), (.38, -.22), (.72, -.1), (.72, .02)], thick=.42)
    bar(LEATHER, (-.05, .42), (.92, .2), .15, .3, .16); cut(CREAM, [(-.34, .2), (-.02, .12), (.16, .8), (-.16, .88)], z=.2, thick=.36)
    for a, b in (((-.5, .3), (-.86, .42)), ((-.46, .46), (-.72, .76)), ((-.52, .16), (-.9, .16))): bar(EMBER, a, b, .09, .1, .1, .03)
def pack():
    for s in (-1, 1): cut(EMBER, rr(s * .72 - .16, -.62, s * .72 + .16, -.02, .1), thick=.3)
    cut(CREAM, rr(-.62, -.88, .62, .5, .24), thick=.5, bevel=.12); cut(CREAM, rr(-.42, -.72, .42, -.2, .1), z=.45, thick=.16, bevel=.06); cut(CREAM, rr(-.58, -.02, .58, .46, .16), z=.45, thick=.14, bevel=.05)
    for x in (-.28, .28): bar(LEATHER, (x, -.24), (x, .44), .11, .57, .06, .02)
    cut(EMBER, rr(-.12, -.42, .12, -.22, .04), z=.6, thick=.06, bevel=.02)
    mesh('primitive_cylinder_add', CREAM, (0, .7, .3), (0, 90, 0), radius=.21, depth=1.3, vertices=48)
    for x in (-.4, .4): mesh('primitive_cylinder_add', EMBER, (x, .7, .3), (0, 90, 0), radius=.225, depth=.13, vertices=48)
def cross(): bar(CREAM, (-.62, -.62), (.62, .62), .34); bar(CREAM, (-.62, .62), (.62, -.62), .34, z=.001)
def funnel(): cut(CREAM, [(-.85, .58), (-.2, -.12), (-.2, -.86), (.2, -.66), (.2, -.12), (.85, .58)], thick=.36); cut(EMBER, rr(-.93, .54, .93, .82, .1), z=.05, thick=.36)
def sort():
    for y, x in ((.6, .5), (.12, .18), (-.36, -.08)): bar(CREAM, (-.9, y), (x, y), .24)
    bar(EMBER, (.6, .28), (.6, -.4), .2); cut(EMBER, [(.28, -.34), (.6, -.8), (.92, -.34)])
def on():
    for x in (-.72, .02): cut(CREAM, [(x, .72), (x + .34, .72), (x + .8, 0), (x + .34, -.72), (x, -.72), (x + .44, 0)])
def coat():
    for s in (-1, 1): bar(CREAM, (s * .56, .42), (s * .82, -.6), .32, 0, .3, .08); bar(EMBER, (s * .79, -.5), (s * .83, -.66), .33, .01, .3, .06)
    cut(CREAM, [(-.52, -.84), (.52, -.84), (.56, .5), (.3, .78), (-.3, .78), (-.56, .5)], z=.04, thick=.34, bevel=.08)
    cut(DARK, [(-.2, .84), (0, .3), (.2, .84)], z=.3, thick=.08, bevel=.02)
    for s in (-1, 1): cut(EMBER, [(s * x, y) for x, y in ((.2, .84), (.42, .7), (.4, .4), (.03, .2))][::s], z=.33, thick=.1, bevel=.03); bar(EMBER, (s * .2, -.46), (s * .38, -.22), .08, .34, .06, .02)
    bar(DARK, (0, .22), (0, -.8), .05, .34, .05, .01)
def hand():
    cut(LEATHER, [(-.42, -.5), (-.52, .06), (.44, .12), (.42, -.5)], thick=.4, bevel=.12)
    for a, b in (((-.4, 0), (-.5, .62)), ((-.13, .05), (-.15, .84)), ((.13, .05), (.2, .8)), ((.36, 0), (.5, .58)), ((-.4, -.25), (-.84, .16))): bar(LEATHER, a, b, .24, .02, .34, .11)
    cut(EMBER, rr(-.5, -.84, .5, -.52, .06), z=0, thick=.46); cut(CREAM, rr(-.13, -.8, .13, -.56, .03), z=.45, thick=.08, bevel=.02)
def bench():
    for x in (-.7, .5): bar(WOOD, (x, -.8), (x, .2), .18, 0, .3)
    bar(WOOD, (-.7, -.45), (.5, -.45), .13, .04, .2); cut(CREAM, rr(-.96, .12, .78, .38, .04), z=.0, thick=.5)
    cut(EMBER, rr(.34, .4, .66, .66, .04), z=.1, thick=.34); bar(DARK, (.62, .52), (.96, .52), .09, .2, .12); bar(DARK, (.9, .3), (.9, .74), .08, .22, .1); bar(LEATHER, (-.7, .48), (-.2, .48), .1, .15, .14); cut(DARK, rr(-.24, .4, -.04, .72, .03), z=.12, thick=.24)
def lock():
    cut(CREAM, disc(0, .3, .5), disc(0, .3, .31), z=.1, thick=.22, bevel=.08); cut(CREAM, rr(-.68, -.84, .68, .22, .12), thick=.46, bevel=.07)
    cut(DARK, disc(0, -.22, .14), z=.44, thick=.05, bevel=.01); bar(DARK, (0, -.24), (0, -.56), .12, .44, .05, .01); cut(EMBER, [(.12, -.8), (.64, -.8), (.64, -.36)], z=.44, thick=.05, bevel=.015)
def tick(): bar(CREAM, (-.76, -.02), (-.2, -.58), .32); bar(CREAM, (-.32, -.6), (.78, .56), .32, z=.001)
def glass():
    for y in (-.8, .8): cut(CREAM, rr(-.62, y - .11, .62, y + .11, .06), thick=.44)
    cut(CREAM, [(-.48, .72), (-.08, 0), (-.48, -.72), (.48, -.72), (.08, 0), (.48, .72)], thick=.26); cut(EMBER, [(-.3, .4), (-.03, 0), (.03, 0), (.3, .4)], z=.24, thick=.06, bevel=.02); cut(EMBER, [(-.34, -.66), (0, -.28), (.34, -.66)], z=.24, thick=.06, bevel=.02)
def down():
    bar(EMBER, (0, .86), (0, .1), .3, .05); cut(EMBER, [(-.42, .16), (0, -.4), (.42, .16)], z=.05); cut(CREAM, [(-.94, -.14), (-.7, -.14), (-.6, -.56), (.6, -.56), (.7, -.14), (.94, -.14), (.8, -.86), (-.8, -.86)], thick=.4)
def bin_body():
    cut(CREAM, [(-.56, .42), (-.44, -.86), (.44, -.86), (.56, .42)], thick=.5, bevel=.1)
    for x in (-.24, 0, .24): bar(DARK, (x * 1.12, .22), (x * .92, -.64), .09, .49, .04, .012)
def lid(at=(0, .56), turn=0):
    a = math.radians(turn); R = lambda p: (at[0] + p[0] * math.cos(a) - p[1] * math.sin(a), at[1] + p[0] * math.sin(a) + p[1] * math.cos(a))
    cut(EMBER, [R(p) for p in rr(-.72, -.09, .72, .09, .06)], z=0, thick=.56, bevel=.05); cut(EMBER, [R(p) for p in rr(-.22, .06, .22, .27, .05)], [R(p) for p in rr(-.13, .06, .13, .18, .02)], z=.12, thick=.3, bevel=.03)
def bin_shut(): bin_body(); lid()
def bin_open(): bin_body(); cut(DARK, rr(-.5, .36, .5, .46, .04), z=.44, thick=.09, bevel=.01); lid((.2, .74), -24)
def eat(): cut(LEATHER, [(.2 + .56 * math.cos(t) * .72 - .4 * math.sin(t) * .7, .2 + .56 * math.cos(t) * .7 + .4 * math.sin(t) * .72) for t in [math.pi * i / 24 for i in range(48)]], thick=.56, bevel=.24); bar(CREAM, (-.2, -.2), (-.7, -.68), .2, .1, .24, .08); cut(CREAM, disc(-.8, -.64, .15), z=.1, thick=.26, bevel=.08); cut(CREAM, disc(-.68, -.8, .15), z=.1, thick=.26, bevel=.08); bar(EMBER, (.2, .36), (.4, .2), .1, .48, .06, .02)
def split():
    for x, m in ((-.5, CREAM), (.5, EMBER)): cut(m, rr(x - .36, -.42, x + .36, .3, .08), thick=.36)
    bar(DARK, (0, .7), (0, -.7), .06, 0, .1, .02)
SIGNS = dict(Book=book, Anvil=anvil, Pack=pack, Cross=cross, Funnel=funnel, Sort=sort, On=on, Coat=coat, Hand=hand, Bench=bench, Lock=lock, Tick=tick, Glass=glass, Down=down, Bin=bin_shut, BinOpen=bin_open, Eat=eat, Split=split)
def sign(name):
    start(64); SIGNS[name]()
    root = bpy.data.objects.new('root', None); sc.collection.objects.link(root)
    for o in list(sc.collection.objects):
        if o is not root: o.parent = root
    root.rotation_euler = (math.radians(-16), math.radians(-20), 0); bpy.context.view_layer.update()
    shoot(f'Sign{name}', 232, 232, 256 / 232, (.001, .001))

PIECES = dict(Window=lambda: window('Window', [(14, 482), (494, 1082), (1094, 1686)]), Halves=lambda: window('Halves', [(14, 844), (856, 1686)]),
    Slot=lambda: nine('Slot', slot('IRON', 'FLOOR')), SlotLit=lambda: nine('SlotLit', slot('IRON', 'DARK', 'CREAM')), SlotOn=lambda: nine('SlotOn', slot('EMBER', 'HOT')),
    Key=lambda: nine('Key', key('IRON')), KeyLit=lambda: nine('KeyLit', key('IRON', 'CREAM')), KeyMain=lambda: nine('KeyMain', key('EMBER')), KeyRed=lambda: nine('KeyRed', key('RED')),
    Tag=lambda: nine('Tag', tag('EMBER'), 60, 30), TagFull=lambda: nine('TagFull', tag('RED'), 60, 30), Menu=lambda: nine('Menu', menu), Groove=lambda: nine('Groove', groove, 120, 26), Fill=lambda: nine('Fill', lambda w, h: shape(EMBER, [round_rect(0, 0, w, h, h / 2)], 0, .08, .03), 80, 16), Knob=lambda: nine('Knob', knob, 48, 48),
    **{f'Sign{n}': (lambda n=n: sign(n)) for n in SIGNS})
if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True); args = [a for a in sys.argv[1:] if a in PIECES]
    for p in args or PIECES: PIECES[p]()
