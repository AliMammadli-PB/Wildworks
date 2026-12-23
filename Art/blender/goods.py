"""The goods that ride the belts and the food, as they are in life: cast bars, rolled plate, a cut gear, a motor, a pleated filter, cuts of venison.
  blender -b -P Art/blender/goods.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb and Icon_<Name>.png, as found.py does.
Every model wears ONE surface: what the parts are made of is baked into one picture each of colour, normals and roughness/metal, so a thing on a belt is one draw call.
Our own shapes; dirt and rust from CC0 photographs. Middle of the foot at the origin, Z up, centimetres; the sizes are those of the models they replace."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from items import *
import found
pieces.clear()
SIZE = 2048
QUICK = '--quick' in sys.argv

# ---- a small language for surfaces. A recipe gets G and gives back colour, roughness, metal, height (cm)
class G:
    def __init__(s, m): s.m, s.t = m, m.node_tree; s.made = {}
    def new(s, kind, **kw):
        n = s.t.nodes.new('ShaderNode' + kind); [setattr(n, k, v) for k, v in kw.items()]; return n
    def put(s, sock, v):
        if isinstance(v, (int, float)): sock.default_value = v if not hasattr(sock.default_value, '__len__') else (v,) * len(sock.default_value)
        elif isinstance(v, (tuple, list)): sock.default_value = (*v, 1)[:len(sock.default_value)]
        else: s.t.links.new(v, sock)
    def do(s, op, *a, clamp=False):
        n = s.new('Math', operation=op, use_clamp=clamp); [s.put(n.inputs[i], v) for i, v in enumerate(a)]; return n.outputs[0]
    def add(s, a, b): return s.do('ADD', a, b)
    def sub(s, a, b): return s.do('SUBTRACT', a, b)
    def mul(s, *a):
        r = a[0]
        for b in a[1:]: r = s.do('MULTIPLY', r, b)
        return r
    def top(s, a, b): return s.do('MAXIMUM', a, b)
    def ramp(s, v, lo, hi, a=0., b=1.):
        n = s.new('MapRange', interpolation_type='SMOOTHSTEP'); [s.put(n.inputs[i], q) for i, q in enumerate((v, lo, hi, a, b))]; return n.outputs[0]
    def mix(s, f, a, b, how='MIX'):
        n = s.new('Mix', data_type='RGBA', blend_type=how, clamp_factor=True); s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]
    @property
    def at(s): # where the point is, in centimetres
        if 'at' not in s.made: g = s.new('TexCoord'); v = s.new('VectorMath', operation='SCALE'); s.put(v.inputs[0], g.outputs['Object']); v.inputs['Scale'].default_value = 100; s.made['at'] = v.outputs[0]; sp = s.new('SeparateXYZ'); s.put(sp.inputs[0], v.outputs[0]); s.made['xyz'] = tuple(sp.outputs)
        return s.made['at']
    @property
    def xyz(s): s.at; return s.made['xyz']
    def scaled(s, k, off=(0, 0, 0)):
        n = s.new('Mapping'); s.put(n.inputs['Vector'], s.at); n.inputs['Scale'].default_value = k if isinstance(k, tuple) else (k,) * 3; n.inputs['Location'].default_value = off; return n.outputs[0]
    def fog(s, size, detail=6, rough=.6, warp=0., off=0., stretch=(1, 1, 1)): # clouds; size: one of them in centimetres
        n = s.new('TexNoise'); s.put(n.inputs['Vector'], s.scaled(tuple(1 / size / q for q in stretch), (off, off * 1.7, off * .3))); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; n.inputs['Distortion'].default_value = warp; return n.outputs[0]
    def cells(s, size, feature='F1', warp=0., stretch=(1, 1, 1), out=0):
        n = s.new('TexVoronoi', feature=feature); v = s.scaled(tuple(1 / size / q for q in stretch))
        if warp:
            w = s.new('TexNoise'); s.put(w.inputs['Vector'], s.scaled(1 / size * .8)); w.inputs['Scale'].default_value = 1; c = s.new('VectorMath', operation='MULTIPLY_ADD'); s.put(c.inputs[0], w.outputs[1]); c.inputs[1].default_value = (warp,) * 3; s.put(c.inputs[2], v); v = c.outputs[0]
        s.put(n.inputs['Vector'], v); n.inputs['Scale'].default_value = 1; return n.outputs[out]
    def photo(s, name, kind='Diffuse', size=60., data=False): # a photograph laid on from six sides; size: what it shows, in centimetres
        im = picture(SRC / name / f'{name}_{kind}.jpg', data=data); n = s.new('TexImage', image=im, projection='BOX', projection_blend=.3); s.put(n.inputs[0], s.scaled(1 / size, (.37, .21, .6))); return n.outputs[0]
    def grey(s, c): n = s.new('RGBToBW'); s.put(n.inputs[0], c); return n.outputs[0]
    def hue(s, c, sat=1., val=1.): n = s.new('HueSaturation'); n.inputs['Saturation'].default_value = sat; n.inputs['Value'].default_value = val; s.put(n.inputs['Color'], c); return n.outputs[0]
    def hollow(s, far=1.2, inside=False): # 1 in the open, 0 deep in a corner
        n = s.new('AmbientOcclusion', samples=8, inside=inside, only_local=False); n.inputs['Distance'].default_value = far * .01; return n.outputs['AO']
    def edge(s, r=.12): # 1 on outer edges
        n = s.new('Bevel', samples=8); n.inputs['Radius'].default_value = r * .01; g = s.new('NewGeometry'); d = s.new('VectorMath', operation='DOT_PRODUCT'); s.put(d.inputs[0], n.outputs[0]); s.put(d.inputs[1], g.outputs['Normal']); return s.mul(s.ramp(s.sub(1, d.outputs['Value']), .004, .07), s.ramp(s.hollow(r * 3), .45, .75))
    def attr(s, name): n = s.new('Attribute', attribute_name=name); q = s.new('SeparateXYZ'); s.put(q.inputs[0], n.outputs['Vector']); return tuple(q.outputs)
    def pic(s, im): # a drawn picture on the part's own layout
        n = s.new('TexImage', image=im); u = s.new('UVMap', uv_map='UVMap'); s.put(n.inputs[0], u.outputs[0]); return n
KNOWN = {}
def stuff(name, recipe, soft=.12):
    """A material from a recipe. soft: how far its edges are rounded in the normals, cm"""
    if name in KNOWN: return KNOWN[name][0]
    m = bpy.data.materials.new('S_' + name); m.use_nodes = True; g = G(m); c, r, k, h = recipe(g); b = m.node_tree.nodes['Principled BSDF']
    n = None
    if soft: v = g.new('Bevel', samples=12); v.inputs['Radius'].default_value = soft * .01; n = v.outputs[0]
    if h is not None: q = g.new('Bump'); q.inputs['Strength'].default_value = 1; q.inputs['Distance'].default_value = .01; g.put(q.inputs['Height'], h); n and g.put(q.inputs['Normal'], n); n = q.outputs[0]
    n and g.put(b.inputs['Normal'], n)
    KNOWN[name] = m, c, r, k; return m
def bake(name, size=SIZE, margin=.0035, at=(0, 0, 0)): # all that lies in parts becomes one body with one surface; `at` is where the drawing's zero ends up, cm
    if QUICK: size = 1024
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in parts]; bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    o = bpy.context.object; parts[:] = [o]; o.data.uv_layers[0].name = 'UVMap'; [o.data.uv_layers.remove(u) for u in o.data.uv_layers[1:]]
    u = o.data.uv_layers.new(name='Bake'); o.data.uv_layers.active = u; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=margin, scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=margin, rotate=True); bpy.ops.object.mode_set(mode='OBJECT')
    ims = {k: bpy.data.images.new(f'T_{name}_{k}', size, size) for k in ('Color', 'ORM', 'Normal')}
    for k in ('ORM', 'Normal'): ims[k].colorspace_settings.name = 'Non-Color'
    used = {s.material for s in o.material_slots}; sc.cycles.samples = 4 if QUICK else 5; row = {m: (c, r, k) for m, c, r, k in KNOWN.values()}
    for kind, im in ims.items():
        for m in used:
            t = m.node_tree; out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); c, r, k = row[m]; g = G(m)
            if kind == 'Normal': g.put(out.inputs[0], t.nodes['Principled BSDF'].outputs[0])
            else:
                e = g.new('Emission')
                if kind == 'Color': g.put(e.inputs[0], c)
                else: q = g.new('CombineColor'); g.put(q.inputs[0], g.ramp(g.hollow(3.), 0, 1, .25, 1)); g.put(q.inputs[1], r); g.put(q.inputs[2], k); g.put(e.inputs[0], q.outputs[0])
                g.put(out.inputs[0], e.outputs[0])
            to = g.new('TexImage', image=im); t.nodes.active = to
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type='NORMAL' if kind == 'Normal' else 'EMIT', margin=10); im.pack()
    m = bpy.data.materials.new('GX_' + name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; g = G(m); tex = lambda k: g.new('TexImage', image=ims[k]).outputs[0]
    g.put(b.inputs['Base Color'], tex('Color')); s = g.new('SeparateColor'); g.put(s.inputs[0], tex('ORM')); g.put(b.inputs['Roughness'], s.outputs[1]); g.put(b.inputs['Metallic'], s.outputs[2]); n = g.new('NormalMap'); g.put(n.inputs['Color'], tex('Normal')); g.put(b.inputs['Normal'], n.outputs[0])
    o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons)); o.data.uv_layers.remove(o.data.uv_layers['UVMap']); o.data.uv_layers[0].name = 'UVMap'; o.data.transform(Matrix.Translation(Vector(at) / 100))
def good(name, **kw): # a piece that is baked
    def add(f):
        def make(): f(); bake(name, **kw)
        pieces[name] = make; return f
    return add
def quads(V, F, mat, smooth=True, angle=.6): o = solid(V, F, mat, 40., smooth); sharp(o, angle); return o
def tag(o, name, values): a = o.data.attributes.new(name, 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', [c for v in values for c in v])

# ---- metals
def rust(g, amount, size=42.): # photographed rust where the mask says so: its colour, and the mask made ragged by it
    c = g.photo('rust_coarse_01', size=size); c = g.mix(g.mul(g.ramp(g.fog(.9, 7, .7, off=13.), .45, .7), .55), c, (.045, .022, .014)); return g.hue(c, .95, 1.1), g.ramp(g.add(amount, g.add(g.mul(g.sub(g.fog(.8, 8, .75, .4, 14.), .5), .75), g.mul(g.grey(c), .5))), .40, .60)
def cast_iron(g): # a bar out of the mould: grey-black skin with pores, rust in the hollows, bright where bars rub
    a, f = g.fog(6, 8, .65), g.fog(.5, 4); pore = g.ramp(g.cells(.55, warp=.4), .10, .30); some = g.ramp(g.fog(3.2, 3, off=7), .48, .62); pit = g.sub(1, g.mul(g.sub(1, pore), some))
    c = g.mix(a, (.075, .078, .085), (.20, .20, .205)); c = g.mix(g.mul(g.ramp(f, .4, .7), .35), c, (.27, .27, .27)); rc, rm = rust(g, g.add(g.ramp(g.fog(9, 6, .7, 1., 3.), .34, .66, .10, .62), g.ramp(g.hollow(1.6), .35, .95, .38, 0)))
    c = g.mix(rm, c, rc); e = g.mul(g.edge(.22), g.ramp(g.fog(1.6, 5, off=2), .36, .56)); c = g.mix(e, c, (.50, .49, .47)); c = g.mix(g.mul(g.sub(1, pit), .7), c, (.03, .022, .018))
    return c, g.mix(e, g.mix(rm, g.ramp(a, .2, .8, .62, .42), .86), .30), g.mix(e, g.mix(rm, .85, .05), 1.), g.add(g.mul(pit, .05), g.add(g.mul(a, .10), g.mul(f, .03)))
def cast_copper(g): # salmon metal under a skin of dark oxide, that is thin on the ridges and rubbed off the edges
    a, b_, f = g.fog(5, 8, .62, .8), g.fog(1.1, 6, .6, 0., 4.), g.fog(.35, 3); x, y, z = g.xyz; crinkle = g.fog(1.5, 3, .5, 1.6, 9., (.45, 1.6, 1)); pore = g.ramp(g.cells(.5, warp=.4), .08, .24); pit = g.sub(1, g.mul(g.sub(1, pore), g.ramp(g.fog(2.5, 3, off=5), .52, .64)))
    ox = g.mul(g.ramp(g.add(g.mul(a, .55), g.add(g.mul(b_, .30), g.mul(f, .18))), .36, .68), .9); c = g.mix(b_, (.62, .27, .16), (.88, .47, .31)); dark = g.mix(g.fog(3, 5, off=2), (.17, .062, .040), (.36, .135, .080)); dark = g.mix(g.ramp(g.fog(4, 4, off=11), .60, .74), dark, (.24, .11, .13))   # here and there the violet of a hot surface
    e = g.mul(g.edge(.24), g.ramp(b_, .34, .52)); m = g.mul(ox, g.sub(1, e)); c = g.mix(m, c, dark); c = g.mix(g.mul(g.sub(1, pit), .6), c, (.03, .014, .01)); c = g.mix(g.ramp(g.hollow(1.2), .2, .75, .55, 0), c, (.05, .03, .022))
    return c, g.mix(m, g.ramp(f, .3, .7, .24, .36), g.ramp(b_, .3, .7, .42, .62)), g.mix(m, 1., .72), g.add(g.mul(crinkle, .11), g.add(g.mul(pit, .05), g.mul(f, .012)))
def mill(g): # hot rolled plate: blue-grey scale with the drag of the rollers, rust from the edges in
    a = g.fog(7, 7, .62, off=1.); s = g.fog(1.2, 5, .6, off=3., stretch=(14, 1, 1)); x, y, z = g.xyz; flake = g.mul(g.ramp(g.fog(1.5, 9, .72, .6, 6.), .58, .63), g.ramp(g.fog(6, 3, off=12), .46, .62)); c = g.mix(a, (.062, .067, .077), (.125, .133, .148)); c = g.mix(g.mul(s, .4), c, (.19, .20, .215)); c = g.mix(g.mul(flake, .5), c, (.24, .235, .23))
    side = g.sub(1, g.ramp(g.hollow(.6), .30, .85)); rim = g.top(g.ramp(g.do('ABSOLUTE', x), 12.4, 15.4), g.ramp(g.do('ABSOLUTE', y), 8.6, 11.4)); rc, rm = rust(g, g.add(g.mul(rim, .52), g.add(g.mul(side, .2), g.ramp(g.fog(5, 6, .7, 1., 8.), .50, .74, 0, .60))), 30.)
    c = g.mix(rm, c, rc); e = g.mul(g.edge(.08), g.ramp(g.fog(1, 4, off=4), .40, .55)); c = g.mix(e, c, (.52, .51, .49)); return c, g.mix(e, g.mix(rm, g.ramp(a, .3, .7, .36, .52), .85), .3), g.mix(e, g.mix(rm, .75, .05), 1.), g.add(g.mul(flake, -.012), g.add(g.mul(rm, .02), g.mul(s, .012)))
def cut_steel(g, tone=(.50, .50, .49)): # off the machine: fine tool marks, a film of oil, first spots of rust
    x, y, z = g.xyz; r = g.do('SQRT', g.add(g.mul(x, x), g.mul(y, y))); rings = g.do('SINE', g.mul(r, 62.)); a, f = g.fog(4, 6, .6), g.fog(.4, 3, stretch=(1, 1, .3)); oil = g.sub(1, g.ramp(g.hollow(1.5), .30, .92)); c = g.mix(a, tuple(v * .82 for v in tone), tone); c = g.mix(g.mul(oil, .8), c, (.045, .036, .028)); spot = g.mul(g.ramp(g.fog(2.2, 8, .7, 0, 5.), .60, .68), .7); c = g.mix(spot, c, (.17, .075, .035)); e = g.edge(.07); c = g.mix(e, c, (.72, .71, .69))
    return c, g.mix(e, g.mix(spot, g.ramp(g.add(a, g.mul(rings, .05)), .3, .7, .24, .40), .7), .2), g.mix(spot, 1., .3), g.add(g.mul(rings, .0035), g.mul(f, .006))
def black_steel(g): # the forged body between hub and rim
    a, f = g.fog(4, 7, .65), g.fog(.35, 4); c = g.mix(a, (.030, .030, .033), (.095, .093, .092)); rc, rm = rust(g, g.ramp(g.fog(4, 6, .7, .8, 6.), .55, .78, 0, .5), 26.); c = g.mix(rm, c, rc); e = g.mul(g.edge(.12), g.ramp(g.fog(1, 4), .36, .5)); c = g.mix(e, c, (.42, .41, .40)); return c, g.mix(e, g.mix(rm, .55, .85), .32), g.mix(e, g.mix(rm, .6, .05), 1.), g.add(g.mul(f, .035), g.mul(a, .05))
def painted(tone, chips=.5, dust=.35): # enamel over cast metal, chipped at the edges, dust and oil in the corners
    def make(g):
        a, f = g.fog(8, 6, .6), g.fog(.6, 5, .6); c = g.mix(a, tuple(v * .84 for v in tone), tuple(min(1, v * 1.08) for v in tone)); w = g.top(g.ramp(g.add(g.mul(g.edge(.20), .75), g.mul(g.fog(1.1, 7, .7, off=3), .62)), .72, .80), g.mul(g.ramp(g.fog(2.2, 9, .75, off=9), .655, .675), chips)); deep = g.sub(1, g.ramp(g.hollow(1.8), .25, .9)); c = g.mix(g.mul(deep, .75), c, (.035, .029, .022)); streak = g.ramp(g.fog(2.4, 5, .6, 0, 2., (1, 1, 4)), .5, .72); c = g.mix(g.mul(streak, dust), c, (.17, .145, .11)); c = g.mix(w, c, g.mix(g.fog(.8, 4), (.14, .06, .03), (.36, .34, .32)))
        return c, g.mix(w, g.add(g.ramp(a, .3, .7, .34, .46), g.mul(streak, .22)), .55), g.mul(w, .7), g.add(g.mul(f, .012), g.mul(w, -.022))
    return make
def plain_(tone, k=.6, metal=0., grain_=.01, size=.4, dirt=.6):
    def make(g):
        a, f = g.fog(5, 6), g.fog(size, 4); c = g.mix(a, tuple(v * .8 for v in tone), tone); deep = g.sub(1, g.ramp(g.hollow(1.2), .25, .9)); c = g.mix(g.mul(deep, dirt), c, (.03, .026, .021)); return c, g.ramp(a, .3, .7, k * .85, min(1, k * 1.15)), metal, g.mul(f, grain_)
    return make
IRON_, COPPER_, PLATE_, CUT, BLACK = (lambda: stuff('iron', cast_iron, .28)), (lambda: stuff('copper', cast_copper, .28)), (lambda: stuff('mill', mill, .06)), (lambda: stuff('cut', cut_steel, .05)), (lambda: stuff('black', black_steel, .25))

def cast(at, turn, m, L=26., w=9.6, h=7.): # a bar poured into an open mould: the set top sinks and wrinkles, the sides are drawn, no edge is straight
    nx, ny, sides = 20, 9, 4; q = rnd(0, 99); lean = [rnd(-.25, .25) for _ in range(4)]; V, F = [], []; I = lambda i, j: i * (ny + 1) + j
    for i in range(nx + 1):
        for j in range(ny + 1):
            u, v = i / nx * 2 - 1, j / ny * 2 - 1; u, v = math.copysign(abs(u) ** .86, u), math.copysign(abs(v) ** .86, v); e = min((1 - abs(u)) * L / w, 1 - abs(v)); k = min(1, e / .30); s = .985 - .035 * max(0, abs(u) + abs(v) - 1.55) / .45
            z = h - .75 * k ** .55 + .30 * n2(u * 3.4 + q, v * 1.6) * k + .16 * n2(u * 9, v * 4.5, q) * k + (1 - k) * .14 * n2(u * 7, v * 7, q) + lean[0] * u * .5; V.append((L / 2 * u * s, w / 2 * v * s, z))
    F = [(I(i, j), I(i + 1, j), I(i + 1, j + 1), I(i, j + 1)) for i in range(nx) for j in range(ny)]; rim = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]; R = len(rim); n0 = len(V); rows = [[I(*p) for p in rim]]
    for l in range(1, sides + 1):
        t = l / sides; row = []
        for p in rim: x, y, z = V[I(*p)]; k = 1 + .17 * min(1, t * 1.06) - (.035 if l == sides else 0); g = .16 * n2(x * .35 + q, y * .5, t * 3); d = Vector((x / L, y / w, 0)).normalized(); row.append(len(V)); V.append((x * (1 + (k - 1) * .42) + d.x * g, y * k + d.y * g, (z - .3) * (1 - t) if l < sides else 0))
        rows.append(row)
    for a, b_ in zip(rows, rows[1:]): F += [(b_[i], b_[(i + 1) % R], a[(i + 1) % R], a[i]) for i in range(R)]
    F.append(tuple(rows[-1][::-1])); k = len(parts); quads(V, F, m, True, 1.1); moved(k, T(*at, turn))
def three(m): cast((-.3, -6.1, 0), .025, m); cast((.4, 6.1, 0), pi - .03, m); cast((.6, .2, 6.75), .075, m)
@good('Copper')
def f(): three(COPPER_())
@good('Ingot')
def f(): three(IRON_())
def strap(x, w, lo, hi, d, m): # a steel band round a bundle, with its seal on top
    t = .09; r = .35; prof = [(-d - t, lo + r), (-d - t, hi - r), (-d + r * .3, hi + t), (d - r * .3, hi + t), (d + t, hi - r), (d + t, lo + r)]; V = [(x + s * w / 2, y, z) for y, z in prof for s in (-1, 1)] + [(x + s * w / 2, y * .985, z - (.12 if z > hi else 0)) for y, z in prof for s in (-1, 1)]; n = len(prof) * 2
    F = [(2 * i + 1, 2 * i, 2 * i + 2, 2 * i + 3) for i in range(len(prof) - 1)] + [(2 * i + e, 2 * i + e + 2, n + 2 * i + e + 2, n + 2 * i + e)[::1 if e else -1] for i in range(len(prof) - 1) for e in (0, 1)]; quads(V, F, m, False)
@good('Plate')
def f(): # five sheets of rolled steel, banded for the road
    m = PLATE_(); z = 0
    for i in range(5):
        t = 1.32; k = len(parts); o = soften(box((0, 0, 0), (30.2, 22.4, t), m), .07); moved(k, T(rnd(-.45, .45), rnd(-.4, .4), z + t / 2, rnd(-.012, .012))); z += t + .05
    bright = stuff('band', lambda g: painted((.030, .034, .045), .6)(g), .03)
    for x in (-8.2, 8.6): strap(x, 1.5, .0, z, 11.75, bright); box((x + rnd(-.1, .1), 2.4, z + .24), (1.75, 2.5, .26), CUT()); [box((x, 2.4 + s, z + .30), (1.8, .22, .26), CUT()) for s in (-.7, 0, .7)]
def involute(N, m, press=math.radians(20)): # the outline of a cut gear, as gears are: N teeth of module m, in centimetres
    r, tip, root = N * m / 2, N * m / 2 + m, N * m / 2 - 1.25 * m; base = r * cos(press); inv = lambda a: math.tan(a) - a; half = lambda q: pi / (2 * N) + inv(press) - inv(math.acos(min(1, base / q))); out = []
    lo = max(base, root) * 1.0005; R = [lo + (tip - lo) * t for t in (0, .33, .7, 1)]
    for i in range(N): c = 2 * pi * i / N; e = half(lo) * 1.12; L = [(root, -e)] + [(q, -half(q)) for q in R]; out += [(q, c + a) for q, a in L] + [(q, c - a) for q, a in L[::-1]]
    return out
@good('Gear')
def f(): # a spur gear: cut teeth, a forged web with six holes, a bored hub with its keyway
    N = 24; P = involute(N, .985); n = len(P); H = 5.2; z0 = .5; V = []; ring = lambda z, d: [((q - d) * cos(a), (q - d) * sin(a), z) for q, a in P]; inner = lambda z: [(9.2 * cos(a), 9.2 * sin(a), z) for q, a in P]
    for r_ in (inner(z0), ring(z0, .16), ring(z0 + .16, 0), ring(z0 + H - .16, 0), ring(z0 + H, .16), inner(z0 + H)): V += r_
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(5) for i in range(n)]; quads(V, F, CUT(), True, .35)
    turned((0, 0, z0), [(9.3, 0), (8.6, 0), (8.2, .9), (4.9, 1.1), (4.4, .6), (4.1, -.45), (2.1, -.45), (2.0, -.35), (2.0, H + 1.05), (2.1, H + 1.15), (4.1, H + 1.15), (4.4, H - .3), (4.9, H - 1.2), (8.2, H - .9), (8.6, H), (9.3, H)], BLACK(), n=48); w = parts[-1]; import bmesh; b = bmesh.new(); b.from_mesh(w.data); bmesh.ops.delete(b, geom=[q for q in b.faces if len(q.verts) > 4], context='FACES'); b.to_mesh(w.data); b.free()
    w.data.materials.append(CUT()); [setattr(p, 'material_index', 1) for p in w.data.polygons if max(math.hypot(*w.data.vertices[v].co[:2]) for v in p.vertices) < .0415]
    s = w.modifiers.new('s', 'WELD'); bpy.context.view_layer.objects.active = w; bpy.ops.object.modifier_apply(modifier='s')
    # close the lathe body into a ring so that holes can be cut
    b = bmesh.new(); b.from_mesh(w.data); e = [q for q in b.edges if q.is_boundary]; bmesh.ops.bridge_loops(b, edges=e); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(w.data); b.free()
    cut_ = []
    for i in range(6): a = (i + .5) * pi / 3; cut_.append(turned((6.55 * cos(a), 6.55 * sin(a), -2), [(1.18, 0), (1.18, 12)], CUT(), n=18))
    cut_.append(box((2.05, 0, 3), (1.1, 1.1, 14), CUT()))
    for q in cut_:
        parts.remove(q); d = w.modifiers.new('b', 'BOOLEAN'); d.object = q; d.operation = 'DIFFERENCE'; d.solver = 'EXACT'; bpy.context.view_layer.objects.active = w; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(q)
    sharp(w, .5)
def nameplate():
    def make():
        W, H = 640, 360; im = Image.new('RGB', (W, H), (150, 150, 146)); d = ImageDraw.Draw(im); F_ = lambda s, b=True: ImageFont_('DejaVuSans-Bold.ttf' if b else 'DejaVuSansMono.ttf', s); d.rectangle((8, 8, W - 9, H - 9), outline=(30, 32, 34), width=5); d.rectangle((8, 8, W - 9, 82), fill=(28, 40, 58)); d.text((26, 20), 'WILDWORKS', (205, 205, 200), F_(46)); d.text((420, 34), '3~ MOTOR', (205, 205, 200), F_(28))
        for i, (a, b_) in enumerate((('kW 2.2', '1430 /min'), ('V 230/400', 'Hz 50'), ('A 8.3/4.8', 'cos 0.81'), ('IP 55', 'Nr 0417'))): y = 98 + i * 60; d.line((8, y + 52, W - 9, y + 52), fill=(60, 62, 64), width=2); d.text((26, y + 8), a, (24, 25, 27), F_(32, False)); d.text((345, y + 8), b_, (24, 25, 27), F_(32, False))
        d.line((328, 90, 328, H - 9), fill=(60, 62, 64), width=2); return picture(save(np.asarray(im, 'f') / 255, 'motorplate_c.jpg'))
    im = make()
    def r(g): c = g.pic(im).outputs[0]; s = g.fog(1.2, 6, .7); d = g.ramp(s, .52, .72); return g.mix(g.mul(d, .55), c, (.10, .075, .05)), g.ramp(s, .3, .7, .32, .6), .8, None
    return stuff('nameplate', r, .03)
@good('Motor')
def f(): # an induction motor: ribbed housing, end shields, fan cowl, terminal box, foot, shaft with its key
    paint_ = stuff('motorpaint', painted((.055, .125, .165), .5)); cz = 9.4; ax = (1, 0, 0); x0, x1 = -9.2, 9.6
    turned((x0, 0, cz), [(7.0, 0), (7.0, x1 - x0)], paint_, ax, 40)
    for i in range(30):
        a = 2 * pi * i / 30
        if sin(a) < -.80 or sin(a) > .86: continue
        k = len(parts); solid([(x, y * (1 if z < 0 else .62), z) for x in (x0 + .5, x1 - .5) for y, z in ((-.24, -1), (.24, -1), (.24, .95), (-.24, .95))], [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0), (0, 1, 2, 3), (7, 6, 5, 4)], paint_, 40.); moved(k, Matrix.Translation((0, 0, cz)) @ Matrix.Rotation(a - pi / 2, 4, 'X') @ Matrix.Translation((0, 0, 7.6)))
    turned((x1 - .3, 0, cz), [(8.3, 0), (8.5, .2), (8.5, 1.6), (8.2, 1.95), (6.2, 2.5), (5.2, 3.3), (3.4, 3.5), (3.2, 4.1), (2.0, 4.15)], paint_, ax, 40)
    turned((x0 + .3, 0, cz), [(8.3, 0), (8.5, .2), (8.5, 1.3), (8.2, 1.5)], paint_, (-1, 0, 0), 40)
    def cowl(g): # sheet metal with slots for the air
        c, r, m, h = painted((.055, .125, .165), .4)(g); x, y, z = g.xyz; z = g.sub(z, cz); d = g.do('SQRT', g.add(g.mul(y, y), g.mul(z, z))); a = g.do('ARCTAN2', y, z); face = g.ramp(x, -14.35, -14.55); slot = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(g.do('FRACT', g.mul(d, .92)), .5)), .27, .23), g.ramp(g.do('ABSOLUTE', g.sub(g.do('FRACT', g.mul(a, 6 / 2 / pi)), .5)), .43, .41)); hole = g.mul(face, slot, g.ramp(d, 2.0, 2.05), g.ramp(d, 7.0, 6.95)); return g.mix(hole, c, (.004, .004, .004)), g.mix(hole, r, .9), g.mix(hole, m, 0), g.add(h, g.mul(hole, -.22))
    turned((x0 - .7, 0, cz), [(8.75, 0), (8.8, .15), (8.8, 3.4), (8.3, 4.35), (7.4, 4.75)], stuff('cowl', cowl, .2), (-1, 0, 0), 40)
    turned((x1 + 3.6, 0, cz), [(1.9, 0), (1.9, 1.2), (1.6, 1.3), (1.6, 8.7), (1.42, 8.9)], CUT(), ax, 24); soften(box((x1 + 9.3, 0, cz + 1.62), (5.4, .72, .7), CUT()), .06)
    [(turned((x1 + 1.35, 7.0 * cos(a), cz + 7.0 * sin(a)), [(.62, 0), (.62, .62), (.5, .72)], BLACK(), ax, 6)) for a in (pi / 4, 3 * pi / 4, 5 * pi / 4, 7 * pi / 4)]
    for s in (-1, 1): # the foot
        soften(box((0, s * 7.3, .75), (15.5, 4.4, 1.5), paint_), .25); [soften(box((x, s * 5.6, 2.3), (2.0, 4.2, 3.4), paint_, (s * -.35, 0, 0)), .25) for x in (-6, 6)]; [turned((x, s * 8.1, 1.45), [(.95, 0), (.95, .25), (.7, .27), (.7, .8), (.55, .95)], BLACK(), n=6) for x in (-5.8, 5.8)]
    soften(box((-.5, 0, 17.6), (8.6, 7.4, 3.4), paint_), .35); soften(box((-.5, 0, 19.75), (9.3, 8.1, 1.1), paint_), .3); [turned((-.5 + x * 3.9, y * 3.3, 20.2), [(.42, 0), (.42, .3), (.3, .42)], CUT(), n=8) for x in (-1, 1) for y in (-1, 1)]
    gland = stuff('gland', plain_((.022, .022, .024), .5)); turned((-.5, 3.6, 17.7), [(1.35, 0), (1.35, 1.0), (1.05, 1.1), (1.05, 1.7), (1.25, 1.75), (1.25, 2.6), (.8, 3.0)], gland, (0, 1, 0), 12); pipe(path((-.5, 6.2, 17.7), (-.5, 7.6, 17.4), (-.9, 8.9, 15.9), (-1.0, 9.2, 13.8), n=4), .52, gland, 8)
    k = len(parts); q = [(-2.5, -1.4), (2.5, -1.4), (2.5, 1.4), (-2.5, 1.4)]; shape('nameplate', [(x, 0, z) for x, z in q], [(0, 1, 2, 3)], nameplate(), [[(0, 0), (1, 0), (1, 1), (0, 1)]]); box((0, .12, 0), (5.1, .2, 2.9), CUT()); moved(k, Matrix.Translation((.2, -8.85, cz + .9)))
@good('Filter')
def f(): # a cartridge for foul air: pleated paper between two pressed caps, a cage of wire mesh, a rubber seal
    def paper(g):
        t, r, z = g.attr('pleat'); a, f = g.fog(4, 6), g.fog(.25, 4); c = g.mix(a, (.50, .43, .30), (.64, .57, .43)); c = g.mix(g.ramp(t, .25, .95, .72, 0), c, (.17, .125, .075)); band = g.do('ABSOLUTE', g.sub(g.do('FRACT', g.mul(z, 1 / 4.6)), .5)); glue = g.mul(g.ramp(band, .055, .035), g.ramp(t, .5, .8)); c = g.mix(g.mul(g.ramp(g.fog(3, 6, .7, 0, 4., (1, 1, 2)), .5, .75), .45), c, (.15, .12, .09)); return g.mix(glue, c, (.60, .55, .42)), g.mix(glue, .93, .35), 0., g.add(g.mul(f, .015), g.mul(glue, .10))
    N, z0, z1 = 52, 1.5, 21.0; V, F, A = [], [], []
    for k, z in enumerate((z0, z1)):
        for i in range(2 * N): out = i % 2 == 0; r = 9.0 if out else 6.7; a = pi * i / N + .012 * n2(i * .7, z); V.append((r * cos(a), r * sin(a), z)); A.append((float(out), r, z))
    M_ = 2 * N; F = [(i, (i + 1) % M_, M_ + (i + 1) % M_, M_ + i) for i in range(M_)]; o = solid(V, F, stuff('paper', paper, .05), 40.); tag(o, 'pleat', A)
    tin_ = stuff('zinc', lambda g: (lambda s, a: (g.mix(g.ramp(g.hollow(1.), .3, .9, .5, 0), g.mix(s, (.34, .35, .36), (.56, .57, .58)), (.07, .06, .05)), g.ramp(s, .1, .9, .30, .48), .95, g.mul(a, .012)))(g.cells(1.3, out=1), g.fog(.5, 3)), .10); rub = stuff('seal', plain_((.020, .020, .021), .75, 0., .012))
    turned((0, 0, 0), [(3.0, .55), (3.2, .15), (8.2, .15), (8.6, 0), (9.7, 0), (9.95, .25), (9.95, 1.8), (9.75, 1.95), (9.3, 1.6)], tin_, n=56)
    turned((0, 0, 20.6), [(9.3, .3), (9.75, 0), (9.95, .15), (9.95, 1.75), (9.7, 2.0), (8.6, 2.0), (8.3, 1.75), (7.3, 1.75), (7.0, 2.0), (5.0, 2.0), (4.8, 1.8), (4.5, -3.0)], tin_, n=56); turned((0, 0, 17.6), [(4.55, 0), (.01, .02)], stuff('deep', plain_((.006, .006, .006), .9)), n=32)
    R_ = [(5.35 + .0, 2.0), (5.35, 3.4), (5.6, 3.75), (6.5, 3.75), (6.75, 3.4), (6.75, 2.0)]; turned((0, 0, 20.6), R_, rub, n=48); o = parts[-1]; import bmesh; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[q for q in b.faces if len(q.verts) > 4], context='FACES'); b.to_mesh(o.data); b.free()
    pipe([(5.36 * cos(2 * pi * i / 40), 5.36 * sin(2 * pi * i / 40), 23.2) for i in range(41)], .5, rub, 6)
    for z in (6.3, 11.2, 16.1): pipe([(9.12 * cos(2 * pi * i / 44), 9.12 * sin(2 * pi * i / 44), z) for i in range(45)], .13, tin_, 4)
    for i in range(16): a = 2 * pi * (i + .5) / 16; pipe([(9.25 * cos(a), 9.25 * sin(a), 1.6), (9.25 * cos(a), 9.25 * sin(a), 20.9)], .13, tin_, 4)

# ---- meat: slices across a haunch
def flesh(cooked):
    def make(g):
        t, hgt, s = g.attr('cut'); x, y, z = g.xyz; a, fine = g.fog(3.4, 6, .6), g.fog(.9, 7, .68, off=4.); fibre = g.fog(.26, 5, .62, .3, stretch=(1, 1, 5)); some = g.fog(3.2, 3, off=6.)
        seam = g.cells(8.4, 'DISTANCE_TO_EDGE', 1.7); line = g.mul(g.ramp(seam, g.ramp(some, .35, .7, .008, .034), .0), g.ramp(some, .36, .56)); marb = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(g.fog(1.2, 6, .66, 1.4, 3.), .5)), .012, .002), g.ramp(g.fog(2.6, 3, off=9.), .50, .66)); up = g.ramp(hgt, .5, .8)
        fat = g.mul(g.ramp(g.add(t, g.mul(g.sub(fine, .5), .20)), .945, .985), g.ramp(g.fog(9, 3, off=8.), .47, .56)); skin_ = g.mul(g.sub(1, up), g.sub(1, fat))
        if not cooked:
            c = g.mix(a, (.115, .007, .009), (.255, .022, .021)); c = g.mix(g.mul(g.ramp(fibre, .40, .74), .42), c, (.37, .062, .052)); c = g.mix(g.mul(g.ramp(fine, .5, .8), .30), c, (.075, .005, .007)); c = g.mix(g.mul(g.top(line, g.mul(marb, .6)), .72), c, (.56, .33, .27)); c = g.mix(g.mul(skin_, .55), c, g.mix(fine, (.09, .010, .014), (.36, .13, .12)))
            c = g.mix(fat, c, g.mix(fine, (.44, .26, .18), (.68, .52, .39))); return c, g.add(g.mix(fat, g.ramp(a, .3, .7, .20, .36), .44), g.mul(g.sub(fibre, .5), .25)), 0., g.add(g.mul(fibre, .075), g.add(g.mul(line, -.05), g.add(g.mul(fine, .09), g.mul(a, .10))))
        crust = g.ramp(g.add(g.mul(g.fog(2.6, 8, .72), .62), g.add(g.mul(fine, .30), g.add(g.mul(g.ramp(t, .7, 1.), .12), g.mul(g.edge(.5), .16)))), .40, .56); c = g.mix(a, (.075, .021, .009), (.185, .060, .023)); c = g.mix(g.mul(g.ramp(fibre, .42, .7), .5), c, (.27, .105, .045)); c = g.mix(g.mul(g.top(line, marb), .40), c, (.30, .14, .06)); c = g.mix(fat, c, g.mix(fine, (.27, .115, .032), (.52, .28, .10)))
        c = g.mix(g.mul(crust, .90), c, g.mix(fine, (.016, .007, .004), (.085, .030, .011))); return c, g.add(g.mix(crust, g.ramp(a, .3, .7, .20, .38), .50), g.mul(g.sub(fine, .5), .4)), 0., g.add(g.mul(fibre, .10), g.add(g.mul(line, -.10), g.add(g.mul(fine, .22), g.mul(a, .12))))
    return stuff('roastflesh' if cooked else 'rawflesh', make, .22)
def boneskin(cooked):
    def make(g): t, h, s = g.attr('cut'); f = g.fog(.35, 5); marrow = g.ramp(t, .60, .48); c = g.mix(f, (.40, .28, .18), (.60, .47, .33)); c = c if not cooked else g.mix(g.fog(1, 4), c, (.20, .10, .045)); return g.mix(marrow, c, (.42, .16, .11) if not cooked else (.16, .075, .035)), g.mix(marrow, .5, .35), 0., g.add(g.mul(f, .03), g.mul(marrow, -.12))
    return stuff('bone' + str(cooked), make, .1)
def slice_(at, turn, tilt, long, wide, thick, cooked, seed): # one cut: the round of the muscle, a bone in it
    q = seed * 7.3; n, K = 48, 9; k0 = len(parts); warp = 1.5 if cooked else 1.
    def rim(a): return 1 + .11 * cos(2 * a + q) + .075 * sin(3 * a + q * 2) + .05 * n2(cos(a) * 2 + q, sin(a) * 2) - .16 * math.exp(-((a - 2.2) / .35) ** 2)
    def top_(x, y, t): return thick * (.5 + .5 * (1 - t ** 7) ** .5) + (.55 * warp * n2(x * .16 + q, y * .16) + .20 * n2(x * .5, y * .5, q)) * (1 - .5 * t)
    V, A, F = [], [], []
    def row(t, z, h): 
        for i in range(n): a = 2 * pi * i / n; x, y = long / 2 * rim(a) * cos(a) * t, wide / 2 * rim(a) * sin(a) * t; V.append((x, y, z(x, y))); A.append((min(1, t * (1 if h > .5 else 1.)), h, seed))
    T_ = [.0 + .125, .3, .48, .65, .8, .9, .96, 1.]
    for t in T_: row(t, lambda x, y, t=t: top_(x, y, t), 1. - .45 * max(0, t - .9) * 10 * .5)
    row(1.015, lambda x, y: thick * .28, .3); row(.97, lambda x, y: .10 + .3 * warp * abs(n2(x * .2 + q, y * .2)), 0.); m = len(T_) + 2
    F = [(k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n) for k in range(m - 1) for i in range(n)] + [tuple(range(n)), tuple(range((m - 1) * n, m * n))[::-1]]
    o = quads(V, F, flesh(cooked), True, 1.4); tag(o, 'cut', A); bx, by = long * .13, -wide * .07; zt = top_(bx, by, .3); r = 1.55; o = turned((bx, by, zt - 1.2), [(r, 0), (r, 1.32), (r * .93, 1.46), (r * .6, 1.40), (r * .5, 1.28), (.02, 1.22)], boneskin(cooked), n=20)
    tag(o, 'cut', [(math.hypot(v.co.x * 100 - bx, v.co.y * 100 - by) / r, 1, seed) for v in o.data.vertices]); moved(k0, T(*at, turn, tilt))
@good('Meat')
def f(): slice_((-3.2, -2.6, .0), .35, 0, 24, 15.5, 3.3, False, 1.); slice_((4.6, 3.8, 1.3), 2.5, .13, 22.5, 14.5, 3.1, False, 2.); slice_((-1.4, 1.6, 4.0), 1.15, -.10, 20.5, 13.5, 3.0, False, 3.)
def chunk(at, dims, turn, seed): # a piece of meat off the knife, drawn together by the fire
    off = Vector((seed * 3.1, seed * 1.7, 4)); w = Vector(dims[::-1]) / 2
    def shape_(d):
        p = Vector([math.copysign(abs(c) ** .62, c) for c in d]); m = max(abs(c) for c in p); p = Vector([c / m * .42 + c * .60 for c in p]); q = Vector((p.x * w.x, p.y * w.y, p.z * w.z)); q *= 1 + .17 * noise.noise(d * 1.5 + off) + .07 * noise.noise(d * 3.6 + off); return q + d * .10 * noise.noise(d * 8 + off)
    o = lump(shape_, flesh(True), (24, 15)); tag(o, 'cut', [(.25 + .72 * max(0, .5 + noise.noise(v.co.normalized() * 1.2 + off)), 1, seed) for v in o.data.vertices]); k = len(parts) - 1; moved(k, T(*at) @ Matrix.Rotation(turn, 4, 'X') @ Matrix.Rotation(.12 * sin(seed * 5), 4, 'Z') @ Matrix.Rotation(pi / 2, 4, 'Y'))   # its poles lie on the stick
@good('Roast')
def f(): # venison on two peeled sticks, as it comes off the campfire
    stick = stuff('stick', lambda g: (lambda a, f, x: (g.mix(g.ramp(g.add(x, g.mul(g.fog(3, 5), 6.)), 14., 20.5), g.mix(a, (.30, .19, .095), (.50, .35, .20)), (.020, .012, .008)), .75, 0., g.mul(f, .03)))(g.fog(1.2, 6, .6, stretch=(9, 1, 1)), g.fog(.35, 5, stretch=(12, 1, 1)), g.xyz[0]), .05)
    for r_, (y, z, a) in enumerate(((-4.1, 3.3, .05), (4.0, 3.2, -.07))):
        k = len(parts); pipe(path((-19.5, 0, -.35), (-8, .15, .1), (6, -.1, -.05), (15, .1, .05), (18.6, 0, 0), n=4), lambda t: .42 if t < .93 else .42 * (1 - (t - .93) / .075), stick, 8)
        x = -8.8
        for i in range(5): L = rnd(4.3, 5.2); chunk((x + L / 2, rnd(-.25, .25), rnd(-.1, .2)), (L * 1.03, rnd(5.8, 6.9), rnd(5.0, 5.9)), rnd(0, 6.28), i + 1 + r_ * 7.); x += L - .12
        moved(k, T(0, y, z, a))

if __name__ == '__main__': run()
