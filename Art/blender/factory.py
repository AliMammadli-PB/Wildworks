"""The factory kit: blender -b -P Art/blender/factory.py   (or python3 with the bpy module; -- Name Name makes only those)
Machines, the power network, belts, pipes, decks, house pieces and everything that rides a belt, to real proportions.
Machines are worn painted steel: paint gone at the edges, dirt in the corners, rust under it, baked into one texture set
each. Large flat pieces (decks, walls) carry repeating photographed surfaces (Poly Haven, CC0: Tools/fetch_polyhaven.py)
where those files are there, and plain drawn ones where they are not.
Writes Art/genesis/factory/Factory.glb and the icons; then Tools/factory_import.py."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *
import kit, os

root = Path(__file__).resolve().parents[1]
out = Path(os.environ.get('WW_OUT') or root / 'genesis/factory')
out.mkdir(parents=True, exist_ok=True)
only = set(sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else None

# ---- surfaces
def worn(name, paint, under=(.17, .155, .14), wear=.5, rust=.35, rough=(.38, .7), metal=0.):
    """Painted or bare metal that has been outdoors: colour drifting a little, edges rubbed to the metal, rust creeping
    from corners, dirt where nothing wipes it off."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; b = t.nodes['Principled BSDF']; new, l = t.nodes.new, t.links.new
    at = new('ShaderNodeTexCoord')
    def fog(scale, detail=6):
        n = new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = .65
        l(at.outputs['Object'], n.inputs['Vector']); return n.outputs['Fac']
    def ramp(v, lo, hi):
        r = new('ShaderNodeMapRange'); r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = lo, hi; l(v, r.inputs['Value']); return r.outputs['Result']
    def do(op, a, c):
        n = new('ShaderNodeMath'); n.operation = op; n.use_clamp = True
        for i, v in enumerate((a, c)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: l(v, n.inputs[i])
        return n.outputs['Value']
    def mix(f, a, c):
        n = new('ShaderNodeMix'); n.data_type = 'RGBA'
        l(f, n.inputs['Factor']) if not isinstance(f, float) else setattr(n.inputs['Factor'], 'default_value', f)
        for i, v in ((6, a), (7, c)):
            if isinstance(v, tuple): n.inputs[i].default_value = (*v, 1)
            else: l(v, n.inputs[i])
        return n.outputs[2]
    bev = new('ShaderNodeBevel'); bev.samples = 6; bev.inputs['Radius'].default_value = .012
    geo = new('ShaderNodeNewGeometry')
    dot = new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; l(bev.outputs['Normal'], dot.inputs[0]); l(geo.outputs['Normal'], dot.inputs[1])
    edge = ramp(do('SUBTRACT', 1., dot.outputs['Value']), .004, .09)       # how far this spot is from flat
    ao = new('ShaderNodeAmbientOcclusion'); ao.samples = 8; ao.inputs['Distance'].default_value = .18
    corner = do('SUBTRACT', 1., ao.outputs['AO'])
    big, small = fog(3.2), fog(26)
    drift = mix(ramp(big, .3, .7), tuple(c * .78 for c in paint), tuple(min(1, c * 1.14) for c in paint))
    scuff = do('MULTIPLY', edge, ramp(small, .62 - .34 * wear, .72 - .2 * wear))
    chips = do('MULTIPLY', ramp(fog(9, 10), .675 - .08 * wear, .70 - .08 * wear), .9)
    bare = do('MAXIMUM', scuff, chips)
    c = mix(bare, drift, under)
    c = mix(do('MULTIPLY', do('MAXIMUM', ramp(corner, .18, .6), chips), do('MULTIPLY', ramp(fog(7, 8), .40, .60), rust * 2)), c, (.16, .058, .022))
    c = mix(do('MULTIPLY', do('ADD', ramp(corner, .12, .7), do('MULTIPLY', ramp(fog(1.7, 9), .48, .72), .55)), .75), c, tuple(k * .22 + .008 for k in paint))   # soot and dust, thick in corners, thin in drifts elsewhere
    l(c, b.inputs['Base Color'])
    r = new('ShaderNodeMapRange'); r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = rough
    l(do('ADD', small, do('MULTIPLY', corner, .5)), r.inputs['Value']); l(r.outputs['Result'], b.inputs['Roughness'])
    bp = new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .22; bp.inputs['Distance'].default_value = .004
    l(do('SUBTRACT', do('MULTIPLY', small, .35), do('MULTIPLY', bare, .5)), bp.inputs['Height']); l(bev.outputs['Normal'], bp.inputs['Normal']); l(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Metallic'].default_value = metal
    return m
M.update(
    yellow=worn('paint_yellow', (.50, .235, .022), wear=.7, rust=.5), green=worn('paint_green', (.075, .14, .10)), blue=worn('paint_blue', (.045, .11, .17)),
    grey=worn('paint_grey', (.20, .21, .21)), white=worn('paint_white', (.52, .51, .47), wear=.35, rust=.25), dark=worn('paint_dark', (.032, .036, .04), wear=.4, rust=.2),
    red=worn('paint_red', (.30, .035, .022)), steel=worn('steel_bare', (.33, .33, .325), (.46, .45, .43), .5, .25, (.26, .5), .85), shaft=worn('steel_polished', (.52, .52, .51), (.6, .6, .58), .2, .05, (.16, .3), .9),
    rusty=worn('steel_rusty', (.17, .075, .04), (.22, .15, .11), .4, .9, (.65, .95), .35), copper=worn('copper_bare', (.62, .24, .11), (.8, .38, .2), .4, 0, (.24, .45), .9),
    rubber=worn('rubber', (.018, .018, .019), (.05, .05, .05), .2, .0, (.7, .95)), ceramic=worn('ceramic', (.34, .15, .08), (.4, .2, .12), 0, 0, (.15, .3)),
    plastic=worn('plastic_grey', (.36, .37, .37), (.42, .43, .43), .2, 0, (.35, .55)), black=worn('plastic_black', (.016, .017, .018), (.04, .04, .04), .2, 0, (.3, .5)), pcb=worn('pcb', (.012, .10, .045), (.03, .16, .08), .1, 0, (.3, .45)),
    gold=worn('brass_gold', (.75, .47, .14), (.8, .5, .16), 0, 0, (.2, .35), .9), wafer=worn('steel_wafer', (.16, .19, .27), (.2, .23, .3), .1, 0, (.06, .16), .9),
    beton=worn('concrete', (.37, .36, .34), (.42, .41, .39), .5, 0, (.8, .97)), wood=M['plank'],
    iron_ore=material('iron_ore', (.10, .042, .025), (.36, .17, .10), (24, 24, 24), rough=(.55, .95), bump=1.), copper_ore=material('copper_ore', (.055, .15, .115), (.33, .20, .11), (17, 17, 17), rough=(.45, .9), bump=1., contrast=(.42, .6)),
    gravel=material('gravel', (.075, .072, .068), (.27, .26, .245), (19, 19, 19), rough=(.7, .97), bump=1.), coal=material('coal', (.006, .006, .007), (.045, .046, .05), (26, 26, 26), rough=(.18, .7), bump=1.), meat=material('meat', (.20, .018, .016), (.46, .085, .07), (22, 40, 22), rough=(.28, .5), bump=.3), fat=material('fat', (.50, .33, .26), (.74, .60, .50), (18, 18, 18), rough=(.35, .6), bump=.3), bone=material('bone', (.50, .43, .32), (.72, .66, .54), (30, 30, 30), rough=(.5, .7), bump=.2), roast=material('roast', (.045, .016, .007), (.26, .105, .04), (20, 20, 20), rough=(.3, .65), bump=.8),
    berry=material('berry', (.16, .006, .012), (.42, .02, .03), (30, 30, 30), rough=(.12, .3), bump=.1), needles=material('needles', (.012, .035, .012), (.045, .10, .028), (60, 60, 60), rough=(.5, .7), bump=0.), leafy=material('leafy', (.025, .06, .012), (.09, .17, .035), (40, 40, 40), rough=(.5, .75), bump=.4),
    clay=material('clay', (.15, .07, .036), (.30, .155, .085), (15, 15, 15), bump=.8))
screen = plain('GX_Screen', (.08, .55, .42), 2.5); amber = plain('GX_Amber', (1., .36, .06), 3.); lamp = plain('GX_Signal', (.4, .4, .4), .2)

def tiled(name, ids, color, rough):
    """A photographed surface that repeats every two metres, by UV."""
    m = bpy.data.materials.new('GX_' + name); m.use_nodes = True
    t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    for i in ids:
        f = root / 'polyhaven' / i / f'{i}_Diffuse.jpg'
        if not f.exists(): continue
        def tex(kind, data):
            n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(str(f).replace('Diffuse', kind)); n.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return n.outputs['Color']
        t.links.new(tex('Diffuse', False), b.inputs['Base Color'])
        s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(tex('arm', True), s.inputs['Color'])
        t.links.new(s.outputs['Green'], b.inputs['Roughness']); t.links.new(s.outputs['Blue'], b.inputs['Metallic'])
        nm = t.nodes.new('ShaderNodeNormalMap'); t.links.new(tex('nor_gl', True), nm.inputs['Color']); t.links.new(nm.outputs['Normal'], b.inputs['Normal'])
        print(name, 'is photographed:', i)
        return m
    print(name, 'is drawn: no photograph on disk')
    return m
T = dict(deck=tiled('Concrete', ('concrete_floor_02', 'concrete_floor_worn_001', 'concrete_wall_006'), (.35, .34, .32), .85),
         girder=tiled('Girder', ('green_metal_rust', 'rusty_metal_02', 'metal_plate'), (.10, .13, .11), .6),
         boards=tiled('Boards', ('weathered_brown_planks', 'brown_planks_03', 'wood_planks_grey'), (.24, .15, .085), .85),
         beam=tiled('Beam', ('brown_planks_03', 'weathered_brown_planks', 'rough_wood'), (.17, .10, .055), .85),
         stone=tiled('Masonry', ('castle_wall_slates', 'rock_wall_08', 'medieval_blocks_02', 'rock_face_03'), (.27, .26, .24), .9),
         shingle=tiled('Shingle', ('roof_09', 'roof_slates_02', 'wood_shingle_01', 'weathered_brown_planks'), (.12, .09, .07), .9))
M.update(T)

# ---- shapes in the game's own axes: X forward, Y right, Z up
def B(x, y, z, w, d, h, mat='grey', bev=.7, rot=(0, 0, 0)): return box((x, -y, z), (w, d, h), mat, bev, (rot[0], rot[1], -rot[2]))
def C(x, y, z, r, h, mat='steel', axis='z', n=28, top=None, bev=0.):
    o = tube((x, -y, z), r, h, mat, n, top, {'z': (0, 0, 0), 'x': (0, pi / 2, 0), 'y': (pi / 2, 0, 0)}[axis])
    if bev:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bev * .01; b.segments = 2; b.limit_method = 'ANGLE'; bpy.ops.object.modifier_apply(modifier='b')
    return o
def R(x, y, z, r, w, mat='steel', axis='z'): return ring((x, -y, z), r, w, mat, {'z': (0, 0, 0), 'x': (0, pi / 2, 0), 'y': (pi / 2, 0, 0)}[axis])
def P(points, r, mat='steel', bend=8., sides=5):
    """A pipe or cable through points, its corners bent."""
    cu = bpy.data.curves.new('p', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r * .01; cu.bevel_resolution = sides; cu.use_fill_caps = True; cu.resolution_u = 6
    pts = [Vector((p[0], -p[1], p[2])) * .01 for p in points]; line = []
    for i, p in enumerate(pts):
        if i in (0, len(pts) - 1): line.append((p, p, p)); continue
        k = min(bend * .01, (pts[i - 1] - p).length * .48, (pts[i + 1] - p).length * .48)
        a, c = p + (pts[i - 1] - p).normalized() * k, p + (pts[i + 1] - p).normalized() * k
        line += [(a, a + (a - p) * .5, a + (p - a) * .56), (c, c + (p - c) * .56, c)]
    s = cu.splines.new('BEZIER'); s.bezier_points.add(len(line) - 1)
    for q, (co, hl, hr) in zip(s.bezier_points, line): q.co, q.handle_left, q.handle_right = co, hl, hr
    o = bpy.data.objects.new('p', cu); sc.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target='MESH')
    return keep(bpy.context.object, mat)
def bolts(x, y, z, r, n, axis='x', size=1.3, mat='steel'):
    for i in range(n):
        a = i * 2 * pi / n; u, v = r * cos(a), r * sin(a)
        C(*((x, y + u, z + v) if axis == 'x' else (x + u, y, z + v) if axis == 'y' else (x + u, y + v, z)), size, 1.4, mat, axis, 6)
def flange(x, y, z, r, axis='x', mat='steel'):
    C(x, y, z, r * 1.5, 3, mat, axis, 32, bev=.4); bolts(*((x + 1.8, y, z) if axis == 'x' else (x, y + 1.8, z) if axis == 'y' else (x, y, z + 1.8)), r * 1.25, 8, axis)
def louvre(x, y, z, w, h, axis='y', n=7, mat='dark'):
    """A framed vent with slanted slats, on a face that looks along axis."""
    for i in range(n):
        k = z - h / 2 + (i + .5) * h / n
        B(x, y, k, w if axis == 'y' else 2.4, 2.4 if axis == 'y' else w, h / n * .35, mat, .2, (.6 if axis == 'y' else 0, .6 if axis == 'x' else 0, 0))
    for s in (-1, 1):
        B(x, y, z + s * h / 2, w + 3 if axis == 'y' else 3, 3 if axis == 'y' else w + 3, 2, 'steel', .3)
        B(x + (s * w / 2 if axis == 'y' else 0), y + (s * w / 2 if axis == 'x' else 0), z, 2 if axis == 'y' else 3, 3 if axis == 'y' else 2, h, 'steel', .3)
def gauge(x, y, z, axis='y', s=1):
    C(x, y, z, 5, 3.5, 'steel', axis, 24); C(*((x, y + s * 1.9, z) if axis == 'y' else (x + s * 1.9, y, z)), 4.2, .4, 'white', axis, 24); B(x + (0 if axis == 'y' else s * 2.2), y + (s * 2.2 if axis == 'y' else 0), z + 1.3, .5, .5, 3.4, 'black', 0)
def skid(w, d, h=10, mat='dark'):
    """The steel base a machine is bolted to the floor by."""
    for s in (-1, 1): B(0, s * (d / 2 - 5), h / 2, w, 9, h, mat, .8); B(s * (w / 2 - 6), 0, h / 2, 9, d - 18, h - 1, mat, .8)
    for a in (-1, 1):
        for c in (-1, 1): C(a * (w / 2 - 12), c * (d / 2 - 5), h + 1, 2.2, 2.6, 'steel', 'z', 6)
def mouth(side, y=0, mat='yellow'):
    """Where a belt runs in (-1) or out (1): a hooded opening whose floor is the height of a belt."""
    x = side * 59
    B(x, y, 58, 18, 66, 5, 'steel', .5); B(x, y, 96, 18, 72, 5, mat, .8)
    for s in (-1, 1): B(x, y + s * 34, 77, 18, 5, 37, mat, .8)
    for i in range(6): B(x - side * 7, y - 26 + i * 10.4, 77, 1.4, 9.6, 31, 'rubber', .3)
def sapling(x, y, z, h):
    """A young fir of h cm: whorls of twigs, each a flat comb of needles."""
    log((x, -y, z), (x, -y, z + h), h * .022, taper=.3, bent=.01, sides=7); verts, faces = [], []
    for k in range(6):
        at, r = z + h * (.22 + .14 * k), h * (.34 - .05 * k)
        for i in range(5):
            a = i * 2 * pi / 5 + k * .7 + random.uniform(-.2, .2); up = random.uniform(.05, .35); way = Vector((cos(a), sin(a), up)); side = Vector((-sin(a), cos(a), 0))
            for j in range(9):
                t = .12 + .11 * j; o = Vector((x, -y, at)) + way * r * t; n = 2.6 * (1.1 - t * .6)
                for d in (-1, 1): m = len(verts); verts += [(o + way * -.35) * .01, (o + way * .35) * .01, (o + side * d * n + way * n * .7 + Vector((0, 0, .5))) * .01]; faces.append((m, m + 1, m + 2) if d < 0 else (m + 1, m, m + 2))
    me = bpy.data.meshes.new('fir'); me.from_pydata(verts, [], faces); o = bpy.data.objects.new('fir', me); sc.collection.objects.link(o); keep(o, 'needles', False)
def spout(side, y=0): # where a pipe goes in or out
    C(side * 58, y, 62, 11, 18, 'steel', 'x', 28); flange(side * 66, y, 62, 11)
def cabinet(x, y, z, w, d, h, mat='grey', face=1):
    B(x, y, z, w, d, h, mat, 1.2); B(x, y + face * (d / 2 + .6), z, w - 6, 1.6, h - 6, mat, .6); B(x + w / 2 - 7, y + face * (d / 2 + 2), z, 1.6, 2, 9, 'steel', .4)

pieces = {}
def piece(name, size=1024):
    def add(f): pieces[name] = (f, size); return f
    return add
def project(o, scale=2.):
    """UVs by the side a face looks to, one repeat every `scale` metres, so that neighbours run on from one another."""
    uv = (o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')).data
    for p in o.data.polygons:
        n = p.normal; k = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            c = o.data.vertices[o.data.loops[li].vertex_index].co
            u = (c.y, c.z) if k == 0 else (c.x, c.z) if k == 1 else (c.x, c.y)
            uv[li].uv = (u[0] / scale, u[1] / scale)

# ---- decks
def slab(z0=0.):
    B(0, 0, -13, 799, 799, 26, 'deck', 1.2)
    for s in (-1, 1):   # a channel round it, two girders under it
        B(0, s * 391, -38, 799, 14, 23, 'girder', .8); B(s * 391, 0, -38, 14, 767, 23, 'girder', .8); B(0, s * 135, -36, 767, 12, 19, 'girder', .6)
@piece('Platform', -1)
def f(): slab()
@piece('Ramp', -1)
def f():
    a = math.atan2(400, 800); n = 800 / cos(a)
    for y, w, h, d, m in ((0, 799, 24, 12, 'deck'), (-391, 14, 22, 35, 'girder'), (391, 14, 22, 35, 'girder'), (-135, 12, 18, 33, 'girder'), (135, 12, 18, 33, 'girder')):
        B(sin(a) * d, y, 200 - cos(a) * d, n - 6, w, h, m, .8, (0, -a, 0))
    for i in range(19): B(-376 + i * 41.5, 0, 12.4 + i * 20.75, 5, 770, 2.4, 'girder', .5, (0, -a, 0))   # treads to hold a boot
@piece('Column', -1)
def f(): # one metre of it: stretched to the ground
    for x in (-1, 1): B(x * 24, 0, -50, 4, 56, 100, 'girder', .3)
    B(0, 0, -50, 44, 5, 100, 'girder', .3)

# ---- belts and pipes. One metre along X, the running surface at z 0: bent along the way by the game
@piece('BeltSeg', 512)
def f():
    B(0, 0, -1.6, 100, 50, 2.6, 'rubber', 0); B(0, 0, -12, 100, 48, 1.6, 'rubber', 0)
    for i in range(10): B(-45 + i * 10, 0, .05, 1.6, 49, 1, 'rubber', 0)
    for s in (-1, 1): B(0, s * 28, -7, 100, 4, 15, 'grey', 0); B(0, s * 28, 1.6, 100, 6, 2.4, 'yellow', 0)
    for i in range(4): C(-37.5 + i * 25, 0, -7, 4, 52, 'steel', 'y', 12)
@piece('BeltLeg', 512)
def f():
    for s in (-1, 1): B(0, s * 25, -50, 6, 6, 100, 'grey', .5)
    B(0, 0, -1.5, 9, 60, 3, 'grey', .5)
@piece('LiftSeg', 1024)
def f(): # the tower of a lift, a metre of it, open towards the belts
    for x in (-1, 1):
        for y in (-1, 1): B(x * 33, y * 35, 50, 6, 6, 100, 'yellow', .5)
    for y in (-1, 1): B(0, y * 35, 50, 60, 1.4, 100, 'grey', 0)
    B(0, 0, 50, 2.4, 46, 100, 'rubber', 0)
@piece('PipeSeg', 512)
def f():
    C(0, 0, 0, 10, 100, 'steel', 'x', 20)
    for s in (-1, 1): C(s * 47.5, 0, 0, 14, 4.8, 'steel', 'x', 20)
@piece('PipeLeg', 512)
def f(): B(0, 0, -50, 7, 7, 100, 'grey', .5); B(0, 0, -11, 9, 28, 3, 'grey', .5)
@piece('PipeRise', 512)
def f(): C(0, 0, 50, 10, 100, 'steel', 'z', 20)
@piece('WireSeg', 256)
def f(): C(0, 0, 0, 1.5, 100, 'rubber', 'x', 8)

# ---- the power network
def insulator(x, y, z, s=1.):
    for i in range(3): C(x, y, z + 3.4 * i * s, (4.6 - .5 * i) * s, 2.4 * s, 'ceramic', 'z', 16, (3.2 - .4 * i) * s)
    C(x, y, z - 3 * s, 1.1 * s, 6 * s, 'steel')
@piece('Pole', 1024)
def f():
    log((0, 0, -30), (0, 0, 246), 8.5, 'bark', 'cut', bent=.004, taper=.8)
    B(0, 0, 226, 9, 92, 8, 'plank', .8); B(0, 8, 226, 1.4, 3, 14, 'steel', .2)
    for s in (-1, 1): insulator(0, s * 39, 236); P([(0, s * 36, 224), (0, 0, 196)], 1.4, 'steel', 0)
    insulator(0, 0, 250)
    B(11, 0, 150, 12, 20, 28, 'grey', 1); P([(9, 0, 164), (9, 0, 222), (0, 0, 250)], 1.1, 'rubber', 10)
@piece('Tower', 2048)
def f():
    for a in (-1, 1):
        for c in (-1, 1):
            B(a * 62, c * 62, 6, 34, 34, 30, 'beton', 2)
            P([(a * 62, c * 62, 10), (a * 15, c * 15, 640), (a * 15, c * 15, 900)], 3.6, 'steel', 0, 2)
    z = [20, 170, 300, 415, 520, 640, 770, 890]
    w = lambda h: 62 - 47 * min(1, max(0, (h - 10) / 630))
    for lo, hi in zip(z, z[1:]):
        for s in (-1, 1):
            for ax in (0, 1):
                q = lambda u, h: (u * w(h), s * w(h), h) if ax else (s * w(h), u * w(h), h)
                P([q(-1, lo), q(1, hi)], 1.7, 'steel', 0, 1); P([q(1, lo), q(-1, hi)], 1.7, 'steel', 0, 1); P([q(-1, hi), q(1, hi)], 1.9, 'steel', 0, 1)
    for h, r in ((700, 150), (830, 120)):
        for s in (-1, 1):
            for x in (-12, 12): P([(x, s * 15, h), (0, s * r, h + 12)], 2.2, 'steel', 0, 1); P([(x, s * 15, h + 50), (0, s * r, h + 12)], 1.8, 'steel', 0, 1)
            for i in range(5): C(0, s * r, h - 4 - 6 * i, 5.5, 3, 'ceramic', 'z', 14, 3)
    C(0, 0, 902, 3, 12, 'steel')
@piece('Socket', 512)
def f(): # on a wall; it looks along X
    B(2.5, 0, 0, 5, 32, 24, 'plastic', 1.2)
    for y in (-7.5, 7.5):
        C(5.4, y, 0, 6.2, 1.6, 'white', 'x', 24)
        for s in (-1, 1): C(6.3, y + s * 2.2, 0, .8, .5, 'black', 'x', 10)
    P([(2, 0, 11), (2, 0, 26)], 1.2, 'rubber', 0)
@piece('Plug', 512)
def f(): # by every machine: the box its wire goes into, on a post of its own, and a lamp over it. Looks along X
    B(0, 0, -72, 5, 5, 126, 'grey', .5); B(0, 0, -110.5, 15, 15, 3, 'grey', .5) # the post goes on under the ground, for a slope
    B(2, 0, 0, 7, 17, 20, 'grey', 1); C(7, 0, -2, 5, 5, 'black', 'x', 20); R(9.4, 0, -2, 4.4, .7, 'steel', 'x')
    C(6.4, 0, 14, 2.9, 2.4, 'steel', 'x', 16)
    ball = tube((8.2, 0, 14), 2.4, 2.4, lamp, 16, 1.4, (0, pi / 2, 0))
@piece('Switch', 1024)
def f():
    B(0, 0, 4, 44, 44, 8, 'beton', 1); B(0, 0, 40, 7, 7, 66, 'steel', .6); cabinet(0, 0, 88, 24, 46, 54, 'grey', 1)
    B(13.5, 0, 90, 3, 30, 38, 'dark', .6); P([(16, -9, 82), (20, -9, 82), (20, -9, 104), (20, 9, 104), (20, 9, 82), (16, 9, 82)], 1.6, 'steel', 3); C(21, 0, 104, 2.8, 20, 'red', 'y')
    B(13, 0, 120, 1, 18, 8, 'yellow', .2)
    for s in (-1, 1): P([(0, s * 15, 60), (0, s * 15, 10)], 2, 'rubber', 0)
@piece('Battery', 2048)
def f():
    skid(130, 130)
    B(0, 0, 80, 118, 112, 138, 'white', 2.2); B(0, 0, 151, 124, 118, 6, 'grey', 1.4)
    for s in (-1, 1): louvre(s * 60, 0, 112, 84, 50, 'x', 9); B(s * 60, 0, 48, 2, 92, 56, 'grey', .6)
    for i in range(3): B(-36 + 36 * i, -57, 82, 30, 2.4, 112, 'grey', .8); B(-26 + 36 * i, -59, 82, 1.8, 2, 12, 'steel', .3)
    B(-36, -58.6, 118, 18, 1, 9, screen, 0)
    for y in (-22, 22): insulator(0, y, 158, 1.3)

# ---- generators
@piece('Windmill', 2048)
def f():
    B(0, 0, 4, 128, 128, 26, 'beton', 3); C(0, 0, 19, 34, 5, 'steel', bev=.6); bolts(0, 0, 22, 29, 12, 'z', 1.8)
    C(0, 0, 380, 25, 722, 'white', n=40, top=14)
    for h in (258, 500): R(0, 0, h, 24.6 - 11 * h / 740, .8, 'white')
    B(24, 0, 60, 4, 22, 56, 'grey', 1); C(0, 0, 736, 17, 12, 'steel')
    B(-6, 0, 758, 104, 38, 38, 'white', 7); B(-20, 0, 780, 50, 22, 6, 'grey', 1.5); C(50, 0, 757, 13, 14, 'steel', 'x')
    P([(-48, 0, 776), (-48, 0, 800)], 1, 'steel', 0); C(-48, 0, 802, 5, 2, 'red'); louvre(-59, 0, 757, 26, 20, 'x', 4)
@piece('Rotor', 1024)
def f(): # turns about X, its hub at the origin
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16); o = bpy.context.object; o.scale = (.26, .17, .17); o.location = (.02, 0, 0); keep(o, 'white')
    for k in range(3):
        a = k * 2 * pi / 3; N = 18; verts, faces = [], []
        for i in range(N + 1):
            t = i / N; r = 12 + 238 * t; ch = (15 if t < .06 else 27 - 21 * t) ; tw = .75 * (1 - t) ** 1.5 + .05; th = max(.7, 5.5 * (1 - t))
            for j in range(12):
                u = j * 2 * pi / 12; px, py = cos(u) * ch / 2, sin(u) * th / 2 * (1 + .5 * cos(u))
                x, y = px * sin(tw) + py * cos(tw), px * cos(tw) - py * sin(tw)
                verts.append((x * .01, (y * cos(a) - r * sin(a)) * .01, (y * sin(a) + r * cos(a)) * .01))
        for i in range(N):
            for j in range(12): q = (j + 1) % 12; faces.append((i * 12 + j, i * 12 + q, (i + 1) * 12 + q, (i + 1) * 12 + j))
        faces.append(tuple(N * 12 + j for j in range(12)))
        me = bpy.data.meshes.new('blade'); me.from_pydata(verts, [], faces); o = bpy.data.objects.new('blade', me); sc.collection.objects.link(o); keep(o, 'white')
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
def engine(paint):
    """A stationary diesel: block, heads, pulley and fan, exhaust, with an alternator behind it."""
    skid(132, 116, 12); B(-14, 0, 46, 74, 40, 52, paint, 3)
    for i in range(3):
        for s in (-1, 1): B(-36 + 22 * i, s * 14, 82, 18, 22, 22, paint, 2, (s * -.35, 0, 0)); B(-36 + 22 * i, s * 19, 95, 15, 17, 5, 'dark', 1, (s * -.35, 0, 0))
        C(-36 + 22 * i, 22, 46, 6, 6, 'dark', 'y')
    for s in (-1, 1): P([(-40, s * 26, 84), (-40, s * 33, 84), (6, s * 33, 84), (14, s * 12, 100), (14, 0, 118)], 3.6, 'rusty', 8)
    C(14, 0, 130, 9, 30, 'rusty', bev=1); C(14, 0, 158, 4.4, 30, 'rusty')
    C(42, 0, 48, 25, 40, 'grey', 'x', 40, bev=1.6); C(63, 0, 48, 19, 5, 'dark', 'x', 36)
    for i in range(16): a = i * pi / 8; B(42, 25.4 * cos(a), 48 + 25.4 * sin(a), 32, 2, 2, 'grey', .3, (0, 0, 0))
    B(42, 0, 78, 26, 26, 18, 'grey', 1.4)
    for h, r in ((34, 13), (64, 8)): C(-54, 0, h, r, 6, 'steel', 'x', 32)
    for s in (-1, 1): P([(-54, s * 12.5, 34), (-54, s * 7.6, 64)], 1, 'rubber', 0, 2)
    louvre(-62, 0, 58, 74, 72, 'x', 12, 'dark'); B(-58, 0, 58, 5, 84, 82, paint, 1.5)
@piece('FuelGen', 2048)
def f():
    engine('yellow'); C(-10, 44, 30, 12, 92, 'red', 'x', 32, bev=2)
    for x in (-40, 18): R(x, 44, 30, 12.4, 1, 'steel', 'x')
    spout(-1, 44); P([(-50, 44, 62), (-44, 44, 62), (-44, 44, 40)], 3, 'steel', 6)
    cabinet(30, -44, 62, 46, 22, 96, 'yellow', -1); gauge(20, -57, 88, 'y', -1); gauge(38, -57, 88, 'y', -1); B(30, -56.6, 70, 20, 1, 10, screen, 0)
@piece('Bio', 2048)
def f():
    skid(130, 126); C(-10, 0, 64, 40, 96, 'green', 'z', 44, bev=2); C(-10, 0, 118, 40, 14, 'green', 'z', 44, 18); C(-10, 0, 158, 9, 70, 'rusty', bev=1); C(-10, 0, 196, 14, 4, 'rusty', top=4)
    for h in (22, 66, 108): R(-10, 0, h, 40.4, 1.3, 'steel')
    mouth(-1, 0, 'green'); C(-10, -41, 48, 15, 5, 'dark', 'y', 32, bev=.8); C(-10, -43.6, 48, 9, 1, amber, 'y', 24); B(-10, -44.4, 48, 18, .8, 1.4, 'dark', 0); B(-10, -44.4, 48, 1.4, .8, 18, 'dark', 0)
    C(44, 0, 44, 22, 38, 'grey', 'x', 36, bev=1.6); P([(20, 24, 96), (44, 24, 96), (44, 18, 60)], 4.6, 'steel', 9); gauge(-34, -34, 92, 'y', -1)
@piece('CoalGen', 2048)
def f(): # a locomotive boiler on a base: coal in at the front, water by the side gate, steam to a turbine
    skid(134, 190, 12)
    for x in (-38, 0, 38): B(x, 0, 6, 9, 174, 11, 'dark', .8)
    for x in (-38, 38): B(x, -8, 31, 9, 56, 40, 'dark', 1) # the saddles it lies in
    C(-6, -8, 78, 38, 112, 'dark', 'x', 48, bev=2)
    for x in (-58, -30, 0, 30, 48): R(x, -8, 78, 38.4, 1.4, 'steel', 'x')
    C(-63, -8, 78, 34, 5, 'dark', 'x', 40, bev=1); bolts(-66, -8, 78, 30, 14)
    mouth(-1, 0, 'dark'); C(-34, -8, 132, 12, 44, 'dark', bev=1); C(-34, -8, 170, 8.5, 90, 'rusty', bev=.8); C(-34, -8, 214, 11, 6, 'rusty', top=9)
    C(14, -8, 118, 13, 14, 'steel', top=9, bev=1); P([(14, -8, 124), (14, -8, 134), (14, 52, 134), (14, 52, 88)], 5, 'steel', 12)
    C(14, 58, 58, 28, 56, 'green', 'x', 44, bev=2); C(50, 58, 58, 20, 26, 'grey', 'x', 36, bev=1.4); C(-20, 58, 58, 14, 14, 'steel', 'x', 30)
    for x in (-4, 32): R(x, 58, 58, 28.4, 1.4, 'steel', 'x')
    B(14, 58, 22, 70, 40, 20, 'dark', 1.4); spout(-1, 64); P([(-50, 64, 62), (-44, 64, 62), (-44, 34, 62), (-30, 26, 62)], 6, 'steel', 10)
    gauge(20, -47, 92, 'y', -1); P([(-50, -34, 64), (-50, -51, 64), (-50, -51, 40), (40, -51, 40), (40, -51, 64), (40, -34, 64)], 2, 'copper', 5); C(-20, -54, 40, 6, 1.6, 'red', 'y', 20)

# ---- machines
@piece('Miner', 2048)
def f(): # a drill rig: four legs, a head with its motors, a chute to the belt
    for a in (-1, 1):
        for c in (-1, 1):
            C(a * 54, c * 54, 2, 13, 8, 'steel', n=24, bev=1); P([(a * 54, c * 54, 4), (a * 32, c * 32, 150)], 5, 'yellow', 0, 3); C(a * 43, c * 43, 77, 6.4, 40, 'dark').rotation_euler = (0, 0, 0)
    for s in (-1, 1): P([(s * 49, -49, 36), (s * 49, 49, 36)], 2.6, 'yellow', 0, 2); P([(-49, s * 49, 36), (49, s * 49, 36)], 2.6, 'yellow', 0, 2)
    B(0, 0, 156, 80, 80, 16, 'yellow', 2); C(0, 0, 172, 24, 18, 'dark', bev=1.4)
    for s in (-1, 1): C(0, s * 27, 190, 12, 44, 'grey', bev=1.6); C(0, s * 27, 214, 10, 5, 'dark'); [B(12 * cos(k * pi / 5), s * 27 + 12 * sin(k * pi / 5), 190, 1.4, 1.4, 34, 'grey', .2) for k in range(10)]
    P([(34, -30, 164), (48, -30, 164), (48, -30, 120), (20, -12, 100)], 2, 'rubber', 9); P([(34, 30, 164), (48, 30, 164), (48, 30, 120), (20, 12, 100)], 2, 'rubber', 9)
    C(0, 0, 40, 26, 36, 'steel', n=36, top=20); mouth(1, 0, 'yellow'); B(38, 0, 58, 36, 52, 5, 'steel', .5, (0, .12, 0)); cabinet(-40, 0, 104, 18, 44, 48, 'grey')
@piece('Drill', 1024)
def f(): # turns about Z; its top at the origin
    C(0, 0, 0, 9, 46, 'shaft'); C(0, 0, -20, 12, 6, 'steel', n=6)
    N = 90; verts, faces = [], []
    for i in range(N + 1):
        a = i * .28; z = -28 - i * .92; r = 17 if i < 78 else 17 - (i - 78)
        for q, h in ((4, 0), (r, 1.4), (r, -1.4), (4, -2.4)): verts.append((q * cos(a) * .01, q * sin(a) * .01, (z + h) * .01))
        if i: k = 4 * i; faces += [(k - 4, k - 3, k + 1, k), (k - 3, k - 2, k + 2, k + 1), (k - 2, k - 1, k + 3, k + 2)]
    me = bpy.data.meshes.new('auger'); me.from_pydata(verts, [], faces); o = bpy.data.objects.new('auger', me); sc.collection.objects.link(o); keep(o, 'steel', False)
    C(0, 0, -66, 5, 84, 'steel'); C(0, 0, -112, 1, 12, 'shaft', top=7)
def tower_walls(w, d, h, mat, z=10):
    B(0, 0, z + h / 2, w, d, h, mat, 2.2)
    for a in (-1, 1):
        for c in (-1, 1): B(a * (w / 2 - 1), c * (d / 2 - 1), z + h / 2, 7, 7, h + 1, 'dark', 1)
@piece('Smelter', 2048)
def f(): # an electric furnace: a banded shell, three electrodes, a glowing tap
    skid(132, 188, 12); C(0, 0, 62, 50, 96, 'rusty', n=48, bev=2.4)
    for h in (22, 52, 104): R(0, 0, h, 50.6, 2, 'steel')
    C(0, 0, 116, 52, 10, 'dark', n=48, bev=2); C(0, 0, 126, 40, 12, 'dark', n=48, top=24)
    for k in range(3): a = k * 2 * pi / 3 + .5; C(15 * cos(a), 15 * sin(a), 156, 5.4, 62, 'coal'); R(15 * cos(a), 15 * sin(a), 172, 6.4, 1.6, 'copper'); P([(15 * cos(a), 15 * sin(a), 172), (15 * cos(a) - 14, 30, 190), (-48, 60 + 8 * k, 150)], 2.2, 'copper', 14)
    B(-44, 72, 84, 42, 40, 146, 'grey', 1.6); louvre(-44, 93, 110, 32, 60, 'y', 8)
    mouth(-1, 0, 'yellow'); mouth(1, 0, 'yellow'); B(52, 0, 63, 26, 14, 3, amber, .4)
    for y in (-64, 64): B(-62, y, 58, 8, 62, 6, 'steel', .6); P([(-58, y, 60), (-30, y * .55, 70)], 11, 'steel', 0, 5)
    B(0, -72, 40, 60, 30, 56, 'grey', 1.6); gauge(-12, -88, 56, 'y', -1); gauge(12, -88, 56, 'y', -1)
@piece('Forester', 2048)
def f(): # a sawyer's stand (a log's y runs the other way, as in the kit): a log on the bench under the blade, the pile it is fed from, young firs to plant in their place
    skid(134, 190, 12); B(0, 0, 13, 124, 178, 3, 'steel', .4)
    B(-2, 0, 34, 112, 58, 40, 'green', 2.2); B(0, 0, 59, 132, 46, 3, 'rubber', .3); mouth(1, 0, 'yellow'); louvre(-20, -29.6, 34, 46, 22, 'y', 6); louvre(-20, 29.6, 34, 46, 22, 'y', 6)
    log((-66, 0, 71), (-2, 0, 71), 10.5, bent=.008); [B(x, s * 14, 66, 7, 6, 16, 'steel', .6) for x in (-52, -22) for s in (-1, 1)]
    C(16, 0, 94, 31, 1.2, 'shaft', 'y', 48); C(16, 0, 94, 7, 5, 'dark', 'y'); C(16, 21, 94, 8, 38, 'grey', 'y', bev=1); [B(16 + 32 * cos(a), 0, 94 + 32 * sin(a), 4.4, 1.6, 4.4, 'steel', .1, (0, .5 - a, 0)) for a in [i * 2 * pi / 30 for i in range(30)]]
    for s in (-1, 1): B(36, s * 5, 112, 26, 1.4, 34, 'yellow', .5)
    B(36, 0, 129.6, 28, 12, 2.4, 'yellow', .6); P([(40, 0, 128), (40, 26, 128), (40, 44, 112), (40, 48, 66)], 5, 'grey', 16)   # a hood over the back of the blade only, and the pipe the sawdust leaves by
    for x in (-48, 40): [B(x, -y, 52, 6, 6, 78, 'yellow', .8) for y in (38, 90)]; B(x, -64, 17, 6, 58, 6, 'yellow', .8)
    random.seed(5); [log((-60 + random.uniform(-3, 3), y, 28 + 16.4 * r), (50 + random.uniform(-6, 6), y, 28 + 16.4 * r), 8.6 + random.uniform(-.7, .4), bent=.008) for r in range(3) for y in [50 + 9 * r + 18 * i for i in range(3 - r)]]
    B(-26, 66, 62, 58, 42, 96, 'green', 2); B(-26, 66, 112, 64, 48, 5, 'dark', 1); louvre(-26, 87.6, 74, 40, 40, 'y', 7); cabinet(-56, 66, 70, 5, 26, 40, 'grey'); B(2.6, 66, 86, 1.6, 28, 20, 'black', .5); [B(3.5, 57 + w / 2, 92.4 - 3.2 * i, .4, w, 1.1, screen, 0) for i, w in enumerate((14, 9, 17, 6, 11))]; B(3, 66, 62, 1.6, 26, 18, 'grey', .4); C(4, 58, 62, 2.4, 2, 'red', 'x'); C(4, 72, 62, 2.4, 2, amber, 'x')
    C(-46, 34, 104, 9, 184, 'yellow', n=32, bev=1); C(-46, 34, 18, 16, 10, 'dark', bev=1); bolts(-46, 34, 23.6, 13, 8, 'z'); R(-46, 34, 194, 10, 2, 'steel')   # the mast its grab turns on
    B(33, 70, 34, 46, 40, 5, 'steel', .5); [B(33 + a * 20, 70 + c * 17, 24, 4, 4, 18, 'steel', .4) for a in (-1, 1) for c in (-1, 1)]; B(33, 70, 40, 44, 38, 9, 'dark', .8)
    for i in range(3):
        for j in range(3):
            x, y = 19 + 14 * i, 58 + 12 * j; C(x, y, 45, 4.4, 4, 'coal', n=14); sapling(x, y, 45, random.uniform(24, 33))
@piece('Grab', 1024)
def f(): # turns about Z on the mast of the sawyer's stand, from log to log
    C(0, 0, 4, 12, 12, 'dark', bev=1); P([(0, 0, 8), (34, 0, 26), (104, 0, 14)], 5.4, 'yellow', 20); P([(8, 0, 4), (44, 0, 18)], 2.6, 'shaft', 0); P([(4, 0, 4), (24, 0, 11)], 4, 'dark', 0)
    C(104, 0, 14, 7, 14, 'steel', 'y', bev=.6); C(104, 0, -4, 3, 30, 'shaft'); C(104, 0, -22, 8, 10, 'dark', bev=1); P([(8, 5, 12), (40, 6, 30), (98, 6, 20), (104, 6, -16)], 1.2, 'rubber', 12)
    for s in (-1, 1): P([(104, s * 3, -26), (104, s * 19, -36), (104, s * 20, -52), (104, s * 8, -64)], 2.6, 'steel', 9)
@piece('Press', 2048)
def f(): # a hydraulic press: two columns, a crown with the cylinder, a ram over the bed
    skid(134, 124, 12); B(0, 0, 36, 100, 84, 46, 'green', 2.4)
    for y in (-1, 1): B(0, y * 46, 104, 44, 16, 182, 'green', 2.4); C(0, y * 32, 108, 4.4, 90, 'shaft')
    B(0, 0, 180, 60, 113, 36, 'green', 3); C(0, 0, 202, 18, 24, 'dark', bev=1.6); C(0, 0, 148, 13, 34, 'shaft'); B(0, 0, 122, 54, 74, 18, 'steel', 1.4); B(0, 0, 108, 40, 54, 10, 'steel', 1)
    B(0, 0, 61, 132, 52, 3, 'rubber', .3); mouth(-1, 0, 'green'); mouth(1, 0, 'green')
    P([(0, -18, 206), (0, -62, 206), (-36, -62, 150), (-36, -62, 60)], 2.4, 'rubber', 12); C(-36, -56, 42, 13, 46, 'grey', bev=1.6); cabinet(30, -60, 92, 28, 12, 44, 'grey', -1); C(30, -68, 104, 3.6, 3, 'red', 'y')
    B(0, 55, 104, 20, 1, 34, 'yellow', .3)
@piece('Assembler', 2048)
def f(): # a cell: a table with the line through it, two jointed arms, a roof frame with lights
    skid(134, 200, 12); B(0, 0, 32, 120, 176, 40, 'grey', 2.4); B(0, 0, 56, 124, 184, 7, 'dark', 1); B(0, 0, 61, 132, 52, 3, 'rubber', .3)
    for a in (-1, 1):
        for c in (-1, 1): B(a * 60, c * 92, 124, 8, 8, 128, 'yellow', .8)
        B(a * 60, 0, 184, 6.4, 176, 6.4, 'yellow', .8)
    for c in (-1, 1): B(0, c * 92, 184, 112, 6.4, 6.4, 'yellow', .8); B(0, c * 30, 180, 90, 9, 4, 'white', .6)
    for s in (-1, 1): # the arms
        x = s * 22; y = s * 58
        C(x, y, 66, 15, 14, 'dark', bev=1.4); C(x, y, 82, 11, 22, 'yellow', bev=1.4); C(x, y, 98, 11, 20, 'yellow', 'x', bev=1.2)
        P([(x, y, 98), (x, y - s * 6, 142)], 7, 'yellow', 0); C(x, y - s * 6, 142, 9, 18, 'yellow', 'x', bev=1.2); P([(x, y - s * 6, 142), (x, y - s * 40, 124)], 5.4, 'yellow', 0); C(x, y - s * 40, 124, 6.4, 12, 'dark', 'x')
        P([(x, y - s * 42, 122), (x, y - s * 46, 96)], 3.4, 'steel', 0)
        for q in (-1, 1): B(x + q * 4, y - s * 46, 88, 2, 4, 14, 'steel', .3)
        P([(x + 8, y, 90), (x + 14, y - s * 4, 126), (x + 9, y - s * 24, 138)], 1.4, 'rubber', 14)
    mouth(1, 0, 'yellow'); mouth(-1, 0, 'yellow')
    for y in (-64, 64): B(-61, y, 58, 14, 62, 5, 'steel', .5); B(-61, y, 94, 14, 62, 4, 'yellow', .6)
    cabinet(30, -93, 84, 40, 12, 50, 'grey', -1); B(30, -100.4, 92, 22, 1, 14, screen, 0)
@piece('Pump', 2048)
def f(): # a well pump: motor on top of a volute, risers and a pressure tank
    skid(128, 118, 10); C(-14, 0, 34, 26, 36, 'blue', n=44, bev=3); C(-14, 0, 60, 16, 18, 'steel', bev=1.2); C(-14, 0, 98, 19, 60, 'blue', bev=2); C(-14, 0, 131, 20, 8, 'dark', bev=2)
    for k in range(18): a = k * pi / 9; B(-14 + 19.6 * cos(a), 19.6 * sin(a), 98, 1.5, 1.5, 50, 'blue', .2)
    P([(-14, -28, 30), (-14, -50, 30), (-14, -50, -30)], 8, 'steel', 12); P([(8, 0, 34), (34, 0, 34), (34, 0, 62), (62, 0, 62)], 9, 'steel', 12); flange(22, 0, 34, 9); spout(1)
    C(30, 40, 62, 18, 96, 'blue', n=40, bev=8); C(30, 40, 12, 14, 8, 'dark'); gauge(34, -6, 84, 'y', -1); P([(34, 0, 70), (34, -6, 84)], 1.4, 'copper', 0); C(34, -12, 40, 8, 2, 'red', 'y', 24)
@piece('OilRig', 2048)
def f(): # a pumpjack: samson post, crank and gearbox, wellhead. Its beam is a model of its own
    B(0, 0, 6, 132, 96, 20, 'beton', 3); B(-6, 0, 22, 124, 50, 12, 'dark', 1.4)
    for s in (-1, 1): P([(-24, s * 26, 26), (0, s * 7, 244)], 4.6, 'green', 0, 3); P([(26, s * 26, 26), (0, s * 7, 244)], 4.6, 'green', 0, 3); B(1, s * 15, 140, 32, 4, 5, 'green', .5)
    C(0, 0, 248, 6, 26, 'steel', 'y'); B(-44, 0, 50, 34, 30, 44, 'green', 2); C(-44, 0, 58, 6, 60, 'steel', 'y')
    for s in (-1, 1): B(-50, s * 28, 44, 16, 7, 58, 'dark', 2, (0, .5, 0)); P([(-52, s * 24, 80), (-58, s * 10, 214)], 2.4, 'green', 0, 3)
    C(-14, 0, 42, 13, 30, 'grey', 'y', bev=1.4); C(58, 0, 30, 9, 36, 'steel'); C(58, 0, 52, 13, 5, 'steel'); C(58, 0, 74, 6, 40, 'steel'); C(58, 0, 128, 1.6, 90, 'shaft'); flange(66, 0, 62, 9); C(58, 0, 62, 9, 16, 'steel', 'x'); C(58, -13, 78, 7, 2, 'red', 'y', 24)
@piece('Beam', 1024)
def f(): # rocks about Y at the origin
    B(-2, 0, 0, 122, 12, 16, 'green', 1.2); B(-2, 0, 9, 122, 18, 2.4, 'green', .5); B(-2, 0, -9, 122, 18, 2.4, 'green', .5); B(-58, 0, -4, 8, 26, 10, 'dark', 1)
    N = 14
    for i in range(N): a = -.75 + 1.5 * i / (N - 1); B(60 * cos(a) + 1, 0, 60 * sin(a), 5, 14, 7.4, 'green', .5, (0, -a, 0)); 
    for s in (-1, 1): P([(46, s * 6, 8), (43, s * 6, 41)], 2, 'green', 0, 2); P([(46, s * 6, -8), (43, s * 6, -41)], 2, 'green', 0, 2)
    C(0, 0, 0, 8, 22, 'steel', 'y')
@piece('Refinery', 2048)
def f(): # a small distillation column with its drums, stairs of pipe between them
    skid(134, 134, 12); C(-18, -14, 128, 24, 228, 'white', n=44, bev=6)
    for h in (30, 84, 138, 192, 226): R(-18, -14, h, 24.6, 1.6, 'steel')
    C(-18, -14, 256, 6, 34, 'steel'); C(38, 30, 62, 20, 92, 'grey', n=40, bev=7); C(-24, 42, 36, 17, 82, 'grey', 'x', 40, bev=6)
    P([(-18, -14, 240), (-18, 26, 240), (38, 30, 200), (38, 30, 106)], 4.6, 'steel', 14); P([(4, -14, 170), (38, -14, 170), (38, -34, 120), (38, -34, 40), (12, -34, 40)], 3.8, 'steel', 12); P([(4, -8, 90), (20, 0, 90), (24, 20, 90)], 3.4, 'copper', 8); P([(38, 48, 40), (20, 52, 40), (10, 44, 40)], 3.8, 'steel', 8)
    spout(-1); spout(1); P([(50, 0, 62), (40, 0, 62), (40, 12, 62)], 7, 'steel', 8); P([(-50, 0, 62), (-40, -6, 62)], 7, 'steel', 0)
    for i in range(20): P([(-44, -22, 24 + i * 10.6), (-44, -6, 24 + i * 10.6)], .9, 'yellow', 0, 2)
    for y in (-22, -6): P([(-44, y, 14), (-44, y, 238)], 1.5, 'yellow', 0, 3)
    gauge(38, 9, 84, 'y', -1); C(38, -40, 84, 7, 2, 'red', 'y', 24)
@piece('Server', 2048)
def f():
    B(0, 0, 6, 132, 128, 12, 'dark', 1.4); B(0, 0, 108, 112, 116, 192, 'black', 1.6); mouth(-1, 0, 'dark'); mouth(1, 0, 'dark')
    for i in range(3):
        x = -36 + 36 * i
        for s in (-1, 1):
            B(x, s * 58.6, 108, 33, 1.6, 182, 'dark', .4)
            for j in range(16):
                z = 26 + j * 10.8; B(x, s * 60, z, 29, 1.6, 9, 'black' if j % 5 else 'plastic', .3)
                if j % 5: [B(x - 11 + 3.4 * k, s * 61, z, 1.4, .5, 1.4, screen if (i * 7 + j * 3 + k) % 4 else amber, 0) for k in range(3)]; B(x + 7, s * 61, z, 12, .6, 5, 'dark', .1)
    for x in (-30, 30): C(x, 0, 207, 22, 6, 'dark', n=36, bev=1); [B(x, 0, 210, 40, 2, 1.4, 'steel', .1, (0, 0, k * pi / 4)) for k in range(4)]
    for y in (-30, 0, 30): P([(-50, y, 204), (-50, y, 216), (50, y, 216), (50, y, 204)], 2, 'rubber', 8)
def junction(paint, outs):
    skid(126, 126, 10); B(0, 0, 32, 104, 104, 46, paint, 2.4); B(0, 0, 56, 116, 116, 7, 'dark', 1); C(0, 0, 61, 24, 3, 'steel', n=40); [B(0, 0, 62.6, 44, 5, 2, 'yellow', .4, (0, 0, k * pi / 3)) for k in range(3)]
    for x, y in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        B(x * 56, y * 56, 60, 26 if x else 50, 50 if x else 26, 3, 'rubber', .3)
        way = 1 if (x, y) in outs else -1
        for s in (-1, 1): B(x * 56 + (s * 29 if y else 0), y * 56 + (s * 29 if x else 0), 66, 22 if x else 5, 5 if x else 22, 13, paint, .8)
        a = math.atan2(y, x) + (0 if way > 0 else pi); [B(x * 56 - cos(a) * 3 + cos(a + s * 2.5) * 6, y * 56 - sin(a) * 3 + sin(a + s * 2.5) * 6, 62, 13, 3.4, 1, 'yellow', 0, (0, 0, a + s * 2.5)) for s in (-1, 1)]
    for a in (-1, 1):
        for c in (-1, 1): B(a * 50, c * 50, 74, 14, 14, 30, paint, 1.6)
@piece('Splitter', 1024)
def f(): junction('blue', ((1, 0), (0, -1), (0, 1)))
@piece('Merger', 1024)
def f(): junction('green', ((1, 0),))
@piece('Sorter', 1024)
def f(): # a splitter that looks at what passes under its eye
    junction('red', ((1, 0), (0, -1), (0, 1)))
    for s in (-1, 1): B(-20, s * 40, 84, 8, 6, 52, 'dark', .8)
    B(-20, 0, 113, 22, 92, 16, 'red', 1.6); C(-6, 0, 112, 7, 8, 'dark', 'x', 30); C(-1.4, 0, 112, 5, 1.4, screen, 'x', 30); B(-20, 0, 122, 14, 30, 3, 'steel', .4)
    for y in (-30, 30): C(-8, y, 113, 2.4, 2, amber, 'x', 16)
    P([(-20, 44, 112), (-20, 54, 104), (-34, 56, 80), (-44, 52, 66)], 1.3, 'rubber', 7)
@piece('DronePort', 2048)
def f(): # belts go in below, the drone stands on the deck above
    skid(136, 136, 10); B(0, 0, 60, 112, 112, 100, 'grey', 2); mouth(1); mouth(-1)
    for s in (-1, 1): louvre(0, s * 57, 66, 66, 46, 'y', 8); cabinet(-34, s * 57, 96, 26, 6, 26, 'yellow', s)
    B(0, 0, 118, 122, 122, 16, 'yellow', 1.5)
    for x in (-1, 1):
        for y in (-1, 1): P([(x * 50, y * 50, 116), (x * 50, y * 50, 140), (x * 98, y * 98, 166)], 4, 'steel', 14); C(x * 50, y * 50, 124, 9, 4, 'dark', bev=.5)
    B(0, 0, 171, 240, 240, 8, 'dark', 1.2)
    for s in (-1, 1): B(0, s * 119, 172, 244, 5, 14, 'steel', .6); B(s * 119, 0, 172, 5, 234, 14, 'steel', .6)
    R(0, 0, 175.6, 84, 2.4, 'yellow'); R(0, 0, 175.4, 58, 1.2, 'white')
    for s in (-1, 1): B(s * 20, 0, 175.6, 9, 60, 1, 'white', .1)
    B(0, 0, 175.6, 32, 9, 1, 'white', .1)
    for x in (-1, 1):
        for y in (-1, 1): C(x * 110, y * 110, 180, 4, 9, 'dark'); C(x * 110, y * 110, 186, 3.2, 5, amber)
    P([(-112, 60, 174), (-112, 60, 262)], 2.2, 'steel'); C(-112, 60, 262, 5, 4, 'dark'); [B(-112 + 13 * cos(a), 60 + 13 * sin(a), 264, 22, 2, 2, 'steel', .3, (0, 0, a)) for a in (0, 2.1, 4.2)]
@piece('Drone', 1024)
def f(): # a carrier: a frame of tubes, four motors, a net of cargo under it. It stands on its skids at 0
    B(0, 0, 21, 62, 34, 12, 'grey', 3); B(4, 0, 29, 40, 24, 7, 'dark', 2); B(-22, 0, 28.5, 16, 20, 6, 'yellow', 1.4); C(33, 0, 19, 5, 5, 'black', 'x', 24, bev=.5); C(36, 0, 19, 3.2, 1, screen, 'x', 20)
    for x in (-1, 1):
        for y in (-1, 1):
            P([(x * 16, y * 10, 22), (x * 52, y * 52, 25)], 2.3, 'dark'); C(x * 52, y * 52, 25, 5.4, 9, 'steel', bev=.5); C(x * 52, y * 52, 30, 2, 5, 'shaft')
            R(x * 52, y * 52, 27, 34, 1.1, 'dark'); [P([(x * 52, y * 52, 25), (x * 52 + 34 * cos(a), y * 52 + 34 * sin(a), 27)], .7, 'dark') for a in (0, 2.09, 4.19)]
    for y in (-1, 1):
        P([(-30, y * 22, 1.6), (30, y * 22, 1.6)], 1.6, 'steel'); [P([(x, y * 12, 17), (x, y * 22, 1.6)], 1.2, 'steel') for x in (-18, 18)]
    B(0, 0, 9, 34, 26, 11, 'wood', .8); [B(x, 0, 9, 2.4, 27, 12, 'steel', .2) for x in (-10, 10)]
    C(-26, 17, 33, 1.6, 2, amber); C(-26, -17, 33, 1.6, 2, amber)
@piece('Blades', 256)
def f():
    C(0, 0, 0, 3, 3, 'dark', n=20)
    for s in (-1, 1): B(s * 16, 0, .4, 30, 4.2, .7, 'black', .2, (.16 * s, 0, 0))
@piece('Tank', 2048)
def f(): # a standing tank for liquids: a ring main at its foot with six flanges, a ladder, a sight glass
    skid(128, 128, 10); C(0, 0, 176, 50, 316, 'white', n=56, bev=9); [R(0, 0, z, 50.6, 1.5, 'steel') for z in (24, 100, 176, 252, 328)]
    C(0, 0, 340, 40, 14, 'white', n=48, top=14, bev=2); C(0, 0, 352, 7, 14, 'steel'); P([(0, 0, 356), (0, 0, 370), (16, 0, 370), (16, 0, 362)], 2.6, 'steel', 5)
    spout(1); spout(-1)
    for s in (-1, 1): P([(-66, s * 64, 62), (-48, s * 64, 62), (-34, s * 40, 62)], 8, 'steel', 9); flange(-64, s * 64, 62, 9); P([(0, s * 66, 62), (0, s * 44, 62)], 9, 'steel', 0); flange(0, s * 64, 62, 10, 'y')
    for i in range(24): P([(44, -40, 26 + i * 13), (44, -24, 26 + i * 13)], .9, 'yellow', 0, 2)
    for y in (-40, -24): P([(44, y, 12), (44, y, 350), (30, y, 356)], 1.6, 'yellow', 4, 3)
    P([(-20, 47, 40), (-20, 56, 46), (-20, 56, 306), (-20, 47, 312)], 2.2, 'steel', 5); C(-20, 56, 176, 3, 220, screen, n=20); gauge(20, 50, 120, 'y', 1); B(0, -50.6, 200, 34, 1.2, 60, 'blue', .4)
@piece('Booster', 1024)
def f(): # a pump in the line: a volute between two flanges, its motor above
    skid(126, 96, 10); C(0, 0, 62, 24, 26, 'blue', 'y', 44, bev=3); C(0, 0, 62, 15, 38, 'steel', 'y', 36, bev=1); P([(-66, 0, 62), (0, 0, 62)], 10, 'steel', 0); P([(0, 0, 62), (66, 0, 62)], 10, 'steel', 0); flange(-64, 0, 62, 11); flange(62, 0, 62, 11); flange(-30, 0, 62, 11); flange(28, 0, 62, 11)
    C(0, 0, 100, 17, 46, 'yellow', n=40, bev=2); C(0, 0, 126, 18, 8, 'dark', bev=1.5); [B(17.4 * cos(k * pi / 8), 17.4 * sin(k * pi / 8), 100, 1.4, 1.4, 38, 'yellow', .2) for k in range(16)]
    for s in (-1, 1): B(0, s * 22, 26, 30, 7, 34, 'dark', 1); B(s * 46, 0, 32, 8, 22, 44, 'dark', 1)
    gauge(-46, 9, 84, 'y', 1); P([(-46, 0, 70), (-46, 9, 84)], 1.3, 'copper', 0); P([(12, 14, 110), (24, 40, 100), (10, 60, 86)], 1.3, 'rubber', 8)
@piece('Fusion', 4096)
def f(): # a small tokamak: a ring in a cage of coils, a column through its middle, water in at the front
    B(0, 0, 8, 134, 188, 16, 'beton', 3); C(0, 0, 100, 13, 176, 'copper', n=40, bev=1); C(0, 0, 192, 26, 12, 'dark', n=48, bev=2); C(0, 0, 22, 30, 14, 'dark', n=48, bev=2)
    R(0, 0, 104, 42, 19, 'white'); R(0, 0, 104, 61.4, 2.2, screen); [R(0, 0, z, 46, 3.4, 'copper') for z in (74, 134)]
    for i in range(12):
        a = i * pi / 6; c, s = cos(a), sin(a); P([(c * 18, s * 18, 62), (c * 40, s * 40, 58), (c * 66, s * 66, 76), (c * 70, s * 70, 104), (c * 66, s * 66, 132), (c * 40, s * 40, 150), (c * 18, s * 18, 146)], 5, 'dark', 14)
    for x in (-1, 1):
        for y in (-1, 1): P([(x * 58, y * 80, 16), (x * 58, y * 80, 196), (x * 20, y * 26, 204)], 4, 'yellow', 16); C(x * 58, y * 80, 20, 8, 5, 'steel', bev=.5)
    spout(-1); P([(-52, 0, 62), (-40, 0, 40), (-24, 0, 28)], 7, 'steel', 9); C(30, 78, 60, 13, 76, 'blue', n=36, bev=4); C(-2, 82, 60, 13, 76, 'blue', n=36, bev=4); P([(30, 78, 98), (30, 78, 112), (30, 60, 116)], 3, 'steel', 6)
    cabinet(34, -80, 66, 48, 18, 98, 'grey', -1); B(34, -91, 88, 26, 1.4, 18, screen, .2); [C(20 + 7 * k, -91.4, 62, 1.6, 1.4, amber, 'y', 14) for k in range(4)]
    B(0, 60, 24, 22, 14, 16, 'dark', 1); gauge(-44, 26, 88, 'y', 1)
@piece('Synth', 4096)
def f(): # a clean box: glass over a bed of light, a gantry with needles, gas bottles behind
    skid(136, 136, 12); B(0, 0, 34, 116, 116, 44, 'white', 2); mouth(1); mouth(-1); [B(-58, s * 64, 58, 20, 22, 5, 'steel', .5) for s in (-1, 1)]
    B(0, 0, 98, 78, 104, 4, 'dark', .8); B(0, 0, 100.6, 62, 84, 1, screen, .2)
    for x in (-1, 1):
        for y in (-1, 1): B(x * 41, y * 54, 134, 5, 5, 150, 'steel', .7)
    B(0, 0, 212, 92, 118, 14, 'white', 2.4); [louvre(0, s * 60, 200, 60, 16, 'y', 3) for s in (-1, 1)]
    for s in (-1, 1): B(0, s * 48, 172, 78, 5, 6, 'dark', .8)
    B(-8, 0, 172, 12, 96, 9, 'yellow', 1); B(-8, 10, 158, 18, 22, 24, 'grey', 1.6); [C(-8 + 5 * k, 10, 134 - abs(k) * 3, 1.3, 30, 'gold', n=14, top=.3) for k in (-1, 0, 1)]
    for i in range(5):
        for j in range(4): B(-20 + 10 * i, -24 + 16 * j, 103, 6, 6, 3.4, 'wafer', .3)
    for i in range(3): C(-20 + 20 * i, 66, 58, 8, 88, ('red', 'blue', 'green')[i], n=28, bev=3); C(-20 + 20 * i, 66, 106, 2.4, 9, 'steel'); P([(-20 + 20 * i, 66, 110), (-20 + 20 * i, 62, 128), (-20 + 20 * i, 56, 138)], 1.1, 'copper', 5)
    cabinet(30, -62, 66, 34, 10, 58, 'grey', -1); B(30, -68.6, 78, 20, 1.2, 14, screen, .2)
@piece('Seed', 512)
def f(): # a capsule with a seedling under glass-green light
    C(0, 0, 7, 8, 14, 'white', n=40, bev=2); R(0, 0, 13.6, 7.6, .8, 'steel'); C(0, 0, 15, 6.6, 2.4, 'coal', n=32); [B(8.1 * cos(a), 8.1 * sin(a), 7, 1, 1, 7, screen, .1) for a in (0, 2.09, 4.19)]
    log((0, 0, 15), (.6, .3, 25), .5, 'bark', 'bark', bent=.05, sides=8)
    for i in range(9): a = i * 2.4; z = 18 + i * .9; r = 5.4 - i * .42; log((0, 0, z), (r * cos(a), r * sin(a), z + 2.2), .5, 'leafy', 'leafy', sides=6)
@piece('Trap', 1024)
def f(): # a deadfall: a slab held up by a notched stick, bait at its foot, a fence of twigs that leads in
    o = stone((-12, 0, 22), 44, .3, 'stone'); o.rotation_euler = (0, -.5, 0); bpy.ops.object.transform_apply(rotation=True)
    log((34, 0, -3), (30, 0, 50), 2.6); log((30, 0, 34), (8, 0, 22), 1.6); log((8, 0, 24), (14, 2, 1), 1.3); [C(8, 0, 22 + i, 2.4, .8, 'rope') for i in (0, 1.6)]
    for i in range(9):
        a = .75 + i * (2 * pi - 1.5) / 8; x, y = 50 * cos(a), 46 * sin(a); log((x, y, -6), (x * 1.06, y * 1.06, random.uniform(22, 34)), 1.7)
    P([(50 * cos(.75 + i * (2 * pi - 1.5) / 8) * 1.03, 46 * sin(.75 + i * (2 * pi - 1.5) / 8) * 1.03, 15 + (i % 2) * 2) for i in range(9)], .9, 'rope', 6)
    [stone((random.uniform(-8, 8) + 12, random.uniform(-9, 9), 1.6), 2.2, .8, 'berry') for _ in range(5)]
@piece('Meat', 512)
def f():
    o = stone((0, 0, 5), 9.5, .55, 'meat'); o = stone((6, 3, 5), 7, .6, 'meat'); stone((-5, -2, 6.4), 6.4, .5, 'fat'); log((8, 2, 5), (19, 5, 6), 1.5, 'bone', 'bone', taper=.9); [stone((19.6, 5 + s * 1.3, 6.2), 2.1, .9, 'bone') for s in (-1, 1)]
@piece('Roast', 512)
def f():
    log((-20, 0, 6), (20, 0, 7), 1.1); stone((-6, 0, 6.4), 7.4, .8, 'roast'); stone((5, 0, 6.6), 6.6, .85, 'roast'); stone((-1, 1, 8), 5, .8, 'roast')
@piece('Berry', 512)
def f(): # a branch of a low bush, with fruit
    for i in range(7):
        a = i * 2 * pi / 7 + random.uniform(-.3, .3); r = random.uniform(10, 17); tip = (r * cos(a), r * sin(a), random.uniform(9, 19)); log((0, 0, -1), tip, .45, 'bark', 'bark', bent=.08, sides=8)
        for k in range(6):
            t = .4 + .12 * k; b = a + (1 if k % 2 else -1) * .8; B(tip[0] * t + 3 * cos(b), tip[1] * t + 3 * sin(b), tip[2] * t + 1, 5, 3.2, .25, 'leafy', .1, (random.uniform(-.5, .5), random.uniform(-.5, .5), b))
        for k in range(3): stone((tip[0] * (.65 + .15 * k) + random.uniform(-1.6, 1.6), tip[1] * (.65 + .15 * k) + random.uniform(-1.6, 1.6), tip[2] * (.65 + .15 * k) - 1.4), 1.25, .95, 'berry')
@piece('Kiln', 2048)
def f(): # a clay and fieldstone kiln with a fire mouth and a chimney
    for z, r, n in ((8, 58, 15), (25, 56, 14), (42, 53, 13), (59, 48, 12), (75, 41, 10), (90, 32, 8), (103, 23, 6)):
        for i in range(n):
            a = i * 2 * pi / n + z * .13
            if z < 45 and abs(((a + pi) % (2 * pi)) - pi) < .36: continue
            stone((r * cos(a), r * sin(a), z), random.uniform(11.5, 14.5), .74)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20); o = bpy.context.object
    for v in o.data.vertices: v.co.z = max(v.co.z, 0)
    rough(o, .08, 3.); o.scale = (.53, .53, 1.08); keep(o, 'clay')
    for h in range(5): R(0, 0, 112 + h * 10, 15 - h * .7, 5.6, 'clay')
    for s in (-1, 1): stone((60, s * 23, 20), 15, 1.5)
    stone((60, 0, 46), 25, .5); B(47, 0, 14, 16, 32, 26, 'char', 3); B(53, 0, 9, 12, 26, 8, amber, 3); [log((46, -12 + 8 * k, 8), (74, -14 + 10 * k, 5), 3, 'char' if k % 2 else 'bark') for k in range(4)]

# ---- the house, in photographed wood: walls end where the floor above begins, so nothing lies in the same plane
def planks(x0, x1, n, make):
    w = (x1 - x0) / n
    for i in range(n): make(x0 + (i + .5) * w, w - .5)
@piece('Base', -1)
def f():
    B(0, 0, -36, 299.4, 299.4, 60, 'stone', 1.5); planks(-149.7, 149.7, 12, lambda x, w: B(x, 0, -3, w, 299.4, 6, 'boards', .4))
@piece('Floor', -1)
def f():
    planks(-149.7, 149.7, 12, lambda x, w: B(x, 0, -2.5, w, 299.4, 5, 'boards', .4))
    for y in (-100, 0, 100): B(0, y, -7.4, 283, 11, 4.8, 'beam', .4)
@piece('Roof', -1)
def f():
    planks(-149.7, 149.7, 12, lambda x, w: B(x, 0, -6, w, 299.4, 4, 'boards', .3))
    for r in range(10): planks(-149.7, 149.7, 9, lambda x, w: B(x, -134.7 + r * 29.9, -1.6 + .4 * (r % 2), w - .6, 33, 2.6, 'shingle', .5, (.05, 0, 0)))
def frame(gap=None):
    for s in (-1, 1): B(0, s * 143.5, 144.8, 13, 12.6, 289.4, 'beam', .9)
    B(0, 0, 283, 13, 274, 13, 'beam', .9); B(0, 0, 7, 13, 274, 13.6, 'beam', .9)
@piece('Wall', -1)
def f():
    frame(); planks(-137, 137, 13, lambda y, w: B(0, y, 145, 7, w, 262, 'boards', .5)); B(0, 0, 145, 11, 274, 11, 'beam', .8)
@piece('Window', -1)
def f():
    frame(); planks(-137, -48, 4, lambda y, w: B(0, y, 145, 7, w, 262, 'boards', .5)); planks(48, 137, 4, lambda y, w: B(0, y, 145, 7, w, 262, 'boards', .5))
    planks(-48, 48, 5, lambda y, w: B(0, y, 56, 7, w, 84, 'boards', .5)); planks(-48, 48, 5, lambda y, w: B(0, y, 246, 7, w, 60, 'boards', .5))
    for s in (-1, 1): B(0, s * 45.6, 157, 12, 6, 120, 'beam', .7); B(0, 0, 157 + s * 57, 14 if s < 0 else 12, 86, 6, 'beam', .7)
    B(0, 0, 157, 5, 5, 109, 'beam', .5); B(0, 0, 157, 5, 85, 5, 'beam', .5)
@piece('Door', -1)
def f(): # the leaf only: it swings
    planks(-63, 63, 7, lambda y, w: B(0, y, 137, 5, w, 260, 'boards', .5))
    for z in (40, 235): B(4, 0, z, 3.4, 118, 14, 'beam', .5)
    B(4, 0, 137, 3.4, 208, 13, 'beam', .5, (1.05, 0, 0)); [B(-3.2, 40, z, 1.6, 46, 5, 'girder', .3) for z in (40, 235)]; P([(6, -50, 126), (11, -50, 126), (11, -50, 146), (6, -50, 146)], 1.3, 'girder', 3)
@piece('DoorFrame', -1)
def f():
    frame(); planks(-137, -72, 3, lambda y, w: B(0, y, 145, 7, w, 262, 'boards', .5)); planks(72, 137, 3, lambda y, w: B(0, y, 145, 7, w, 262, 'boards', .5))
    for s in (-1, 1): B(0, s * 69, 141, 12, 6, 255, 'beam', .7)
    B(0, 0, 273, 12, 132, 7, 'beam', .7)
@piece('Stairs', -1)
def f():
    for s in (-1, 1): B(0, s * 68, 143, 424, 6, 26, 'beam', .8, (0, -pi / 4, 0))
    for i in range(15): B(-140 + i * 20, 0, 10 + i * 20, 27, 131, 4.6, 'boards', .5)
@piece('Station', 2048)
def f(): # the old observatory: a concrete hut, a lattice mast, a dish that listens
    B(0, 0, 8, 140, 140, 22, 'beton', 3); B(0, 0, 82, 118, 112, 130, 'white', 2); B(0, 0, 151, 130, 124, 9, 'dark', 1.6); B(60, -22, 72, 3, 46, 108, 'green', 1); C(63, -5, 70, 1.6, 4, 'steel', 'x')
    B(59.6, 32, 94, 2, 34, 30, screen, 0); [B(60.6, 32 + s * 18, 94, 3, 3, 36, 'steel', .3) for s in (-1, 1)]; louvre(0, 57, 104, 50, 36, 'y', 6); cabinet(-20, -57, 70, 44, 12, 66, 'grey', -1)
    for a in (-1, 1):
        for c in (-1, 1): P([(a * 24, c * 24, 154), (a * 9, c * 9, 500)], 2.2, 'steel', 0, 2)
    w = lambda h: 24 - 15 * (h - 154) / 346
    for lo, hi in zip(range(160, 480, 40), range(200, 520, 40)):
        for s in (-1, 1):
            P([(-w(lo), s * w(lo), lo), (w(hi), s * w(hi), hi)], 1., 'steel', 0, 1); P([(s * w(lo), -w(lo), lo), (s * w(hi), w(hi), hi)], 1., 'steel', 0, 1); P([(-w(hi), s * w(hi), hi), (w(hi), s * w(hi), hi)], 1., 'steel', 0, 1); P([(s * w(hi), -w(hi), hi), (s * w(hi), w(hi), hi)], 1., 'steel', 0, 1)
    C(0, 0, 520, 1.4, 60, 'steel'); C(0, 0, 551, 3, 5, amber)
    N, K = 32, 7; v, q = [], []
    for i in range(K + 1):
        r = 46 * i / K
        for j in range(N): a = j * 2 * pi / N; v.append(((26 + r * r / 120) * .01, r * cos(a) * .01, (392 + r * sin(a)) * .01))
    for i in range(K):
        for j in range(N): n = (j + 1) % N; q.append((i * N + j, i * N + n, (i + 1) * N + n, (i + 1) * N + j))
    me = bpy.data.meshes.new('dish'); me.from_pydata(v, [], q); o = bpy.data.objects.new('dish', me); sc.collection.objects.link(o); keep(o, 'white')
    s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .015; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='s')
    [P([(43, 44 * cos(a), 392 + 44 * sin(a)), (74, 0, 392)], .9, 'steel', 0, 2) for a in (.5, 2.6, 4.7)]; C(74, 0, 392, 5, 9, 'dark', 'x'); C(16, 0, 392, 8, 24, 'dark', 'x')

# ---- what rides a belt: about twenty centimetres, lying on z 0
def rocks(mat, n=3, size=8.5):
    def f():
        for i in range(n): a = i * 2 * pi / n; stone((size * .72 * cos(a), size * .72 * sin(a), size * .55), size * random.uniform(.8, 1.1), .8, mat)
        stone((0, 0, size * 1.25), size * .85, .8, mat)
    return f
for name, mat in dict(Stone='gravel', Clay='clay', IronOre='iron_ore', CopperOre='copper_ore', Coal='coal').items(): pieces[name] = (rocks(mat), 512)
# The same ores as they stand out of the ground: about two metres across
def outcrop(mat):
    def f():
        [stone((random.uniform(-62, 62), random.uniform(-48, 48), random.uniform(4, 30)), random.uniform(34, 62), random.uniform(.6, .95), mat) for i in range(6)]
        stone((0, 0, 48), 60, 1.05, mat)
    return f
for name, mat in dict(Stone='gravel', IronOre='iron_ore', CopperOre='copper_ore', Coal='coal').items(): pieces['Outcrop' + name] = (outcrop(mat), 2048)
def ingots(mat):
    def f():
        for x, y, z in ((0, -7, 0), (0, 7, 0), (0, 0, 7.4)):
            o = B(x, y, z + 3.6, 27, 11, 7, mat, .9)
            for v in o.data.vertices:
                if v.co.z > (z + 3.6) * .01: v.co.x *= .88; v.co.y = -y * .01 + (v.co.y + y * .01) * .76
    return f
pieces['Copper'] = (ingots('copper'), 512); pieces['Ingot'] = (ingots('steel'), 512)
@piece('Plate', 512)
def f():
    for i in range(4): B(random.uniform(-.8, .8), random.uniform(-.8, .8), 1 + 2 * i, 30, 22, 1.7, 'steel', .3, (0, 0, random.uniform(-.05, .05)))
@piece('Gear', 512)
def f():
    C(0, 0, 2.6, 10.6, 4.4, 'steel', n=48, bev=.4); C(0, 0, 2.8, 4.6, 7, 'shaft', bev=.4); C(0, 0, 3, 2.4, 7.4, 'black')
    for i in range(20): a = i * pi / 10; B(11.6 * cos(a), 11.6 * sin(a), 2.6, 3.4, 1.9, 4.2, 'steel', .4, (0, 0, a))
    for i in range(5): a = i * 2 * pi / 5; C(7.5 * cos(a), 7.5 * sin(a), 5, 1.5, .6, 'black')
def coil(mat, r=10.5, w=1.15):
    def f():
        for i in range(4):
            for j in range(3): R(0, 0, w + i * w * 1.8, r - j * w * 1.9, w, mat)
        for i in range(3): a = i * 2 * pi / 3; B((r - 2) * cos(a), (r - 2) * sin(a), 4.4, 9, 2, 9, 'black' if mat != 'rope' else 'bark', .5, (0, 0, a))
    return f
pieces['Cable'] = (coil('copper'), 512); pieces['Rope'] = (coil('rope', 9.5, 1.5), 512)
@piece('Motor', 512)
def f():
    C(0, 0, 9, 8, 21, 'green', 'x', 36, bev=.7); [B(0, 8.4 * cos(a), 9 + 8.4 * sin(a), 17, 1, 1, 'green', .2) for a in [i * pi / 9 for i in range(18)]]
    C(12, 0, 9, 8.4, 3.4, 'dark', 'x', 36, bev=.6); C(-12.4, 0, 9, 8.4, 4.4, 'dark', 'x', 36, bev=1); C(18, 0, 9, 1.9, 11, 'shaft', 'x'); B(0, 0, 19.6, 9, 7, 5, 'grey', .6); [B(x, y, 1, 5, 7, 2, 'green', .3) for x in (-7, 7) for y in (-6, 6)]
@piece('Filter', 512)
def f():
    C(0, 0, 11, 8.4, 18, 'white', n=40); [B(8.6 * cos(a), 8.6 * sin(a), 11, 1.6, .7, 17, 'linen', .1, (0, 0, a)) for a in [i * pi / 18 for i in range(36)]]; C(0, 0, 1.6, 10, 3, 'dark', bev=.6); C(0, 0, 20.6, 10, 3, 'dark', bev=.6); C(0, 0, 23, 4, 3, 'steel')
@piece('Concrete', 512)
def f(): B(0, 0, 6, 28, 18, 12, 'beton', .8); [C(x, 0, 12, 2.6, .8, 'black') for x in (-7, 7)]
@piece('Plastic', 512)
def f():
    for x, y, z in ((-7, 0, 0), (7, 0, 0), (0, 0, 8.4)): B(x, y, z + 4, 13, 19, 8, 'white', 1.4); B(x, y, z + 4, 13.3, 3, 8.3, 'blue', .3)
@piece('Silicon', 512)
def f():
    for i in range(5): C(0, 0, .5 + 1.5 * i, 11.5, .5, 'wafer', n=48)
    B(0, 0, 4, 26, 26, .6, 'black', .2); [B(a * 11, c * 11, 4, 3, 3, 9, 'black', .5) for a in (-1, 1) for c in (-1, 1)]
def board(w, d, chips, z=1.):
    B(0, 0, z, w, d, .7, 'pcb', .1); [C(a * (w / 2 - 1.6), c * (d / 2 - 1.6), z, .9, .9, 'gold') for a in (-1, 1) for c in (-1, 1)]
    for x, y, a, c, h in chips: B(x, y, z + .35 + h / 2, a, c, h, 'black', .15); [B(x + k * a * .11, y + s * (c / 2 + .5), z + .5, a * .06, 1, .3, 'steel', 0) for k in range(-4, 5) for s in (-1, 1)]
@piece('Circuit', 512)
def f():
    board(26, 18, ((0, 0, 8, 8, 1.2), (-8.5, 3, 4, 5, .9), (8.5, -4, 4, 6, .9))); [C(8 + 2.6 * (i % 2), 3 + 2.4 * (i // 2), 2.8, 1, 3, 'shaft', n=14) for i in range(4)]; [B(-10 + 1.7 * i, -7.4, 1.6, .9, 2.4, .6, 'gold', 0) for i in range(8)]
@piece('NeuralChip', 512)
def f():
    B(0, 0, 1, 24, 24, 1.6, 'pcb', .2); B(0, 0, 2.3, 15, 15, 1.4, 'shaft', .3); B(0, 0, 3.2, 9, 9, .5, 'wafer', .1); [B(a * 9.6, c * 5, 2.2, 3, 7, 1.2, 'black', .2) for a in (-1, 1) for c in (-1, 1)]; [B(-10.5 + 1.75 * i, s * 11, 1.95, .8, 1.6, .2, 'gold', 0) for i in range(13) for s in (-1, 1)]
@piece('Computer', 512)
def f():
    B(-4, 0, 11, 24, 11, 22, 'dark', .8); louvre(-4, -5.8, 14, 14, 9, 'y', 5); [B(8.2, y, 17, .5, 3, 1.4, 'steel', .1) for y in (-2, 2)]; B(8.3, 0, 12, .4, 5, .8, screen, 0); B(8.3, 0, 6, .5, 8, 6, 'black', .2); [B(x, y, .4, 3, 2, .8, 'rubber', .2) for x in (-13, 5) for y in (-4, 4)]
@piece('Model', 512)
def f():
    B(0, 0, 4, 20, 26, 8, 'shaft', .9); B(0, 0, 8.3, 15, 20, .7, 'black', .3); B(0, 0, 8.8, 11, 15, .4, screen, 0); [B(10.2, -9 + 3 * i, 4, .6, 1.4, 3, 'gold', 0) for i in range(7)]; [B(0, s * 13.2, 4, 12, .8, 1.2, amber, 0) for s in (-1, 1)]
@piece('Biomass', 512)
def f(): [log((-9, y, z), (9, y + random.uniform(-1, 1), z), 3.3, 'straw', 'straw', bent=0, taper=1, sides=12) for y, z in ((-7, 3.3), (0, 3.3), (7, 3.3), (-3.5, 9), (3.5, 9))]
@piece('Plank', 512)
def f(): [B(random.uniform(-1, 1), -6 + 6.3 * (i % 3), 1.2 + 2.5 * (i // 3), 34, 6, 2.2, 'plank', .25) for i in range(9)]
@piece('Wood', 512)
def f(): [log((-15, y, z), (15, y, z), r, bent=.01) for y, z, r in ((-5.6, 5.4, 5.4), (5.6, 5, 5.2), (0, 14, 5))]
def drum(paint):
    def f():
        C(0, 0, 13, 8.6, 25, paint, n=40, bev=.6); [R(0, 0, z, 8.7, .55, paint) for z in (1, 9, 17.6, 25)]; C(4.6, 0, 26, 1.7, 1, 'steel'); C(-3, 3, 25.8, 1, .8, 'steel')
    return f
pieces['Fuel'] = (drum('red'), 512); pieces['Oil'] = (drum('dark'), 512); pieces['Water'] = (drum('blue'), 512)

def build():
    for name, (make, size) in pieces.items():
        if only and name not in only: continue
        random.seed(sum(map(ord, name)))
        make()
        for o in parts:   # a round stone needs no thirteen hundred faces when there are ninety of them
            if len(parts) > 40 and len(o.data.polygons) > 1000:
                d = o.modifiers.new('d', 'DECIMATE'); d.ratio = .16; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d')
        if size == -1:
            for o in parts: project(o)
            finish(name, 0)
            o = kit.done[-1]; used = [s.material for s in o.material_slots]; order = list(dict.fromkeys(used))
            idx = [order.index(used[p.material_index]) for p in o.data.polygons]; o.data.materials.clear(); [o.data.materials.append(m) for m in order]; o.data.polygons.foreach_set('material_index', idx)
        else:
            finish(name, size)

    SHOWN['Windmill'] = {'Rotor': (62, 0, 742)}; SHOWN['Miner'] = {'Drill': (0, 0, 120)}; SHOWN['OilRig'] = {'Beam': (0, 0, 252)}; SHOWN['Forester'] = {'Grab': (-46, -34, 197)}
    hidden = ('Blades', 'Column', 'BeltLeg', 'LiftSeg', 'PipeSeg', 'PipeLeg', 'PipeRise', 'WireSeg', 'Plug', 'Rotor', 'Drill', 'Beam', 'Grab', 'DoorFrame', 'BeltSeg', 'OutcropStone', 'OutcropIronOre', 'OutcropCopperOre', 'OutcropCoal')
    icons(out, skip=hidden)
    export(out / ('Field.glb' if only else 'Factory.glb'))   # a few pieces by name: a kit of their own, so that the big one need not be made again

if __name__ == '__main__': build()
