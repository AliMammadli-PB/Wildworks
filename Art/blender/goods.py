"""The goods that ride the belts, as they are in life: cast bars, rolled plate, a cut gear, a motor, a pleated filter.
  blender -b -P Art/blender/goods.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb and Icon_<Name>.png, as found.py does.
Every model wears ONE surface: what the parts are made of is baked into one picture each of colour, normals and roughness/metal, so a thing on a belt is one draw call.
Our own shapes; dirt and rust from CC0 photographs. Middle of the foot at the origin, Z up, centimetres; the sizes are those of the models they replace."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from items import *
import bmesh, found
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
GLASS = {}   # materials one can see into, by name: how much of the light each point stops. They come out as a second, blended surface on the same pictures
GLOW = {}    # what burns, by name: the light it gives, 0..1; the strength of it is the 5 of all live coals (GenesisCamp.cpp, GXEmber)
def stuff(name, recipe, soft=.12):
    """A material from a recipe. soft: how far its edges are rounded in the normals, cm"""
    if name in KNOWN: return KNOWN[name][0]
    m = bpy.data.materials.new('S_' + name); m.use_nodes = True; g = G(m); c, r, k, h = recipe(g); b = m.node_tree.nodes['Principled BSDF']
    n = None
    if soft: v = g.new('Bevel', samples=12); v.inputs['Radius'].default_value = soft * .01; n = v.outputs[0]
    if h is not None: q = g.new('Bump'); q.inputs['Strength'].default_value = 1; q.inputs['Distance'].default_value = .01; g.put(q.inputs['Height'], h); n and g.put(q.inputs['Normal'], n); n = q.outputs[0]
    n and g.put(b.inputs['Normal'], n)
    KNOWN[name] = m, c, r, k; return m
def lowered(): # parts made fine (o['tris'] says how many triangles they may keep) get a light twin; the fine ones stay to be looked at by the bake
    if not any('tris' in o for o in parts): return []
    fine = []
    for i, o in enumerate(parts):
        q = found.twin(o); fine.append(o); parts[i] = q; have = sum(len(p.vertices) - 2 for p in q.data.polygons)
        if 'tris' in o: found.thin(q, o['tris'] / have); q.data.polygons.foreach_set('use_smooth', [True] * len(q.data.polygons)); e = q.data.attributes.get('sharp_edge'); e and q.data.attributes.remove(e)
    return fine
def filled(im, met, steps=70): # where no ray met the fine body, and round every island, the nearest colour goes on
    n = im.size[0]; a = np.empty(n * n * 4, 'f'); im.pixels.foreach_get(a); a = a.reshape(n, n, 4); has = met.copy(); a[~has] = 0
    for _ in range(steps):
        total, count = np.zeros((n, n, 3), 'f'), np.zeros((n, n), 'f')
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)): h = np.roll(has, d, ax); total += np.roll(a[..., :3], d, ax) * h[..., None]; count += h
        new = ~has & (count > 0)
        if not new.any(): break
        a[new, :3] = total[new] / count[new][:, None]; has |= new
    a[..., 3] = 1; im.pixels.foreach_set(a.ravel()); im.update()
def lessened(o, small, k=.2): # islands of the open layout that lie mostly where small() says so shrink
    b = bmesh.from_edit_mesh(o.data); u = b.loops.layers.uv.active; todo = set(b.faces)
    while todo:
        first = todo.pop(); isle, line = [first], [first]
        while line:
            for l in line.pop().loops:
                for q in l.edge.link_loops:
                    if q.face in todo and {tuple(round(c, 5) for c in x[u].uv) for x in (l, l.link_loop_next)} == {tuple(round(c, 5) for c in x[u].uv) for x in (q, q.link_loop_next)}: todo.discard(q.face); isle.append(q.face); line.append(q.face)
        if sum(p.calc_area() for p in isle if small(p.calc_center_median() * 100, p.normal)) > .8 * sum(p.calc_area() for p in isle):
            for p in isle:
                for l in p.loops: l[u].uv = l[u].uv * k
    bmesh.update_edit_mesh(o.data)
def bake(name, size=SIZE, margin=.003, reach=.35, at=(0, 0, 0), gap='FRACTION', cut=None, small=None, split=()): # all that lies in parts becomes one body with one surface; reach: how far in cm the light body may lie from the fine one; at: where the drawing's zero ends up, cm; cut(middle, normal): faces nobody can ever see go; small(middle, normal): faces hardly seen get a fifth of the picture; split: places along X, cm, where a long body is parted so that its pieces lie closer on the picture
    if QUICK: size = 1024
    fine = lowered()
    if len(fine) > 1: # one body to look at: the bake goes over the whole picture once for each
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in fine]; bpy.context.view_layer.objects.active = fine[0]; bpy.ops.object.join(); fine = [bpy.context.object]
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in parts]; bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    o = bpy.context.object; parts[:] = [o]; o.data.uv_layers[0].name = 'UVMap'; [o.data.uv_layers.remove(u) for u in o.data.uv_layers[1:]]
    if cut: b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[p for p in b.faces if cut(p.calc_center_median() * 100, p.normal)], context='FACES'); [bmesh.ops.split_edges(b, edges=[e for e in bmesh.ops.bisect_plane(b, geom=[*b.verts, *b.edges, *b.faces], dist=1e-5, plane_co=(x * .01, 0, 0), plane_no=(1, 0, 0))['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]) for x in split]; bmesh.ops.triangulate(b, faces=b.faces); b.to_mesh(o.data); b.free()
    u = o.data.uv_layers.new(name='Bake'); o.data.uv_layers.active = u; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=margin, scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); small and lessened(o, small); bpy.ops.uv.pack_islands(margin=margin, margin_method=gap, shape_method='CONCAVE', rotate=True); bpy.ops.object.mode_set(mode='OBJECT')
    ims = {k: bpy.data.images.new(f'T_{name}_{k}', size, size, alpha=bool(fine)) for k in ('Color', 'ORM', 'Normal')}
    for k in ('ORM', 'Normal'): ims[k].colorspace_settings.name = 'Non-Color'
    used = {s.material for q in (fine or [o]) for s in q.material_slots}; clear = [o.data.materials[p.material_index].name in GLASS for p in o.data.polygons]
    if any(clear): ims['Clear'] = bpy.data.images.new(f'T_{name}_Clear', size, size, alpha=bool(fine)); ims['Clear'].colorspace_settings.name = 'Non-Color'
    if any(m.name in GLOW for m in used): ims['Glow'] = bpy.data.images.new(f'T_{name}_Glow', size, size, alpha=bool(fine))
    sc.cycles.samples = 4 if QUICK else 5; row = {m: (c, r, k) for m, c, r, k in KNOWN.values()}
    for kind, im in ims.items():
        for m in used:
            t = m.node_tree; out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); c, r, k = row[m]; g = G(m)
            if kind == 'Normal': g.put(out.inputs[0], t.nodes['Principled BSDF'].outputs[0])
            else:
                e = g.new('Emission')
                g.put(e.inputs[0], c)
                if kind == 'Clear': g.put(e.inputs[0], GLASS.get(m.name, 1.))
                if kind == 'Glow': g.put(e.inputs[0], GLOW.get(m.name, (0., 0., 0.)))
                if kind == 'ORM': q = g.new('CombineColor'); g.put(q.inputs[0], g.ramp(g.hollow(3.), 0, 1, .25, 1)); g.put(q.inputs[1], r); g.put(q.inputs[2], k); g.put(e.inputs[0], q.outputs[0])
                g.put(out.inputs[0], e.outputs[0])
            to = g.new('TexImage', image=im); t.nodes.active = to
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; more = {}
        if fine:
            if kind == 'Color':
                blank = bpy.data.materials.new('blank'); blank.use_nodes = True; o.data.materials.clear(); o.data.materials.append(blank); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons))
                for a in ('diffuse', 'glossy', 'transmission', 'volume_scatter', 'shadow'): setattr(o, 'visible_' + a, False)
            to = G(blank).new('TexImage', image=im); blank.node_tree.nodes.active = to; [q.select_set(True) for q in fine]; more = dict(use_selected_to_active=True, cage_extrusion=reach * .01, max_ray_distance=reach * .025)
        bpy.ops.object.bake(type='NORMAL' if kind == 'Normal' else 'EMIT', margin=0 if fine else 10, **more); fine or im.pack()
    if fine:
        n = size * size * 4; a = np.empty(n, 'f'); ims['ORM'].pixels.foreach_get(a); a = a.reshape(size, size, 4); met = (a[..., 3] > .5) & (a[..., 0] > .02) # an unmet ray leaves black, and no surface has a red of nothing there
        ims['Normal'].pixels.foreach_get(b_ := np.empty(n, 'f')); out_ = b_.reshape(size, size, 4)[..., 2] > .55 # a normal that looks into the body came from its far side
        [(filled(im, met & out_ if k == 'Normal' else met), im.pack()) for k, im in ims.items()]
    if any(clear): a, b_ = (np.empty(size * size * 4, 'f') for _ in 'ab'); ims['Color'].pixels.foreach_get(a); ims['Clear'].pixels.foreach_get(b_); seen = bpy.data.images.new(f'T_{name}_Glass', size, size, alpha=True); a[3::4] = b_[0::4]; seen.pixels.foreach_set(a); seen.pack()
    for q in fine: bpy.data.objects.remove(q)
    for a in ('diffuse', 'glossy', 'transmission', 'volume_scatter', 'shadow'): setattr(o, 'visible_' + a, True)
    m = bpy.data.materials.new('GX_' + name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; g = G(m); tex = lambda k: g.new('TexImage', image=ims[k]).outputs[0]
    g.put(b.inputs['Base Color'], tex('Color')); s = g.new('SeparateColor'); g.put(s.inputs[0], tex('ORM')); g.put(b.inputs['Roughness'], s.outputs[1]); g.put(b.inputs['Metallic'], s.outputs[2]); n = g.new('NormalMap'); g.put(n.inputs['Color'], tex('Normal')); g.put(b.inputs['Normal'], n.outputs[0])
    if 'Glow' in ims: g.put(b.inputs['Emission Color'], tex('Glow')); b.inputs['Emission Strength'].default_value = 5
    o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons))
    if any(clear): n = m.copy(); n.name = f'GX_{name}Glass'; q = next(q for q in n.node_tree.nodes if q.type == 'TEX_IMAGE' and q.image == ims['Color']); q.image = seen; n.node_tree.links.new(q.outputs[1], n.node_tree.nodes['Principled BSDF'].inputs['Alpha']); n.surface_render_method = 'BLENDED'; n.use_backface_culling = True; o.data.materials.append(n); o.data.polygons.foreach_set('material_index', [int(c) for c in clear])
    o.data.uv_layers.remove(o.data.uv_layers['UVMap']); o.data.uv_layers[0].name = 'UVMap'; o.data.transform(Matrix.Translation(Vector(at) / 100))
def good(name, **kw): # a piece that is baked
    def add(f):
        def make(): f(); bake(name, **kw)
        pieces[name] = make; return f
    return add
def quads(V, F, mat, smooth=True, angle=.6): o = solid(V, F, mat, 40., smooth); sharp(o, angle); return o
def tag(o, name, values): a = o.data.attributes.new(name, 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', [c for v in values for c in v])

# ---- metals
def rust(g, amount, size=42., soft=.10): # photographed rust where the mask says so: its colour, and the mask made ragged by it; soft: how wide it runs out
    c = g.photo('rust_coarse_01', size=size); c = g.mix(g.mul(g.ramp(g.fog(.9, 7, .7, off=13.), .45, .7), .55), c, (.045, .022, .014)); return g.hue(c, .95, 1.1), g.ramp(g.add(amount, g.add(g.mul(g.sub(g.fog(.8, 8, .75, .4, 14.), .5), .75), g.mul(g.grey(c), .5))), .5 - soft, .5 + soft)
def cast_iron(g): # a bar out of the mould: grey-black skin with pores, rust in the hollows, bright where bars rub
    a, f = g.fog(6, 8, .65), g.fog(.5, 4); pore = g.ramp(g.cells(.55, warp=.4), .10, .30); some = g.ramp(g.fog(3.2, 3, off=7), .48, .62); pit = g.sub(1, g.mul(g.sub(1, pore), some))
    c = g.mix(a, (.075, .078, .085), (.20, .20, .205)); c = g.mix(g.mul(g.ramp(f, .4, .7), .35), c, (.27, .27, .27)); rc, rm = rust(g, g.add(g.ramp(g.fog(9, 6, .7, 1., 3.), .34, .66, .10, .62), g.ramp(g.hollow(1.6), .35, .95, .38, 0)), soft=.022)
    c = g.mix(rm, c, rc); e = g.mul(g.edge(.22), g.ramp(g.fog(1.6, 5, off=2), .36, .56)); c = g.mix(e, c, (.50, .49, .47)); c = g.mix(g.mul(g.sub(1, pit), .7), c, (.03, .022, .018))
    return c, g.mix(e, g.mix(rm, g.ramp(a, .2, .8, .62, .42), .86), .30), g.sub(1, rm), g.add(g.mul(pit, .05), g.add(g.mul(a, .10), g.mul(f, .03)))
def cast_copper(g): # salmon metal under a skin of dark oxide, that is thin on the ridges and rubbed off the edges
    a, b_, f = g.fog(5, 8, .62, .8), g.fog(1.1, 6, .6, 0., 4.), g.fog(.35, 3); x, y, z = g.xyz; crinkle = g.fog(1.5, 3, .5, 1.6, 9., (.45, 1.6, 1)); pore = g.ramp(g.cells(.5, warp=.4), .08, .24); pit = g.sub(1, g.mul(g.sub(1, pore), g.ramp(g.fog(2.5, 3, off=5), .52, .64)))
    ox = g.mul(g.ramp(g.add(g.mul(a, .55), g.add(g.mul(b_, .30), g.mul(f, .18))), .36, .68), .9); c = g.mix(b_, (.62, .27, .16), (.88, .47, .31)); dark = g.mix(g.fog(3, 5, off=2), (.17, .062, .040), (.36, .135, .080)); dark = g.mix(g.ramp(g.fog(4, 4, off=11), .60, .74), dark, (.24, .11, .13))   # here and there the violet of a hot surface
    e = g.mul(g.edge(.24), g.ramp(b_, .34, .52)); m = g.mul(ox, g.sub(1, e)); c = g.mix(m, c, dark); c = g.mix(g.mul(g.sub(1, pit), .6), c, (.03, .014, .01)); c = g.mix(g.ramp(g.hollow(1.2), .2, .75, .22, 0), c, (.05, .03, .022))
    return c, g.mix(m, g.ramp(f, .3, .7, .24, .36), g.ramp(b_, .3, .7, .42, .62)), 1., g.add(g.mul(crinkle, .11), g.add(g.mul(pit, .05), g.mul(f, .012)))
def mill(g): # hot rolled plate: blue-grey scale with the drag of the rollers, rust from the edges in
    a = g.fog(7, 7, .62, off=1.); s = g.fog(1.2, 5, .6, off=3., stretch=(14, 1, 1)); x, y, z = g.xyz; flake = g.mul(g.ramp(g.fog(1.5, 9, .72, .6, 6.), .58, .63), g.ramp(g.fog(6, 3, off=12), .46, .62)); c = g.mix(a, (.085, .092, .105), (.165, .175, .195)); c = g.mix(g.mul(s, .4), c, (.25, .26, .28)); c = g.mix(g.mul(flake, .5), c, (.24, .235, .23))
    side = g.sub(1, g.ramp(g.hollow(.6), .30, .85)); rim = g.top(g.ramp(g.do('ABSOLUTE', x), 12.4, 15.4), g.ramp(g.do('ABSOLUTE', y), 8.6, 11.4)); rc, rm = rust(g, g.add(g.mul(rim, .52), g.add(g.mul(side, .2), g.ramp(g.fog(5, 6, .7, 1., 8.), .50, .74, 0, .60))), 30., .022)
    c = g.mix(rm, c, rc); e = g.mul(g.edge(.08), g.ramp(g.fog(1, 4, off=4), .40, .55)); c = g.mix(e, c, (.52, .51, .49)); return c, g.mix(e, g.mix(rm, g.ramp(a, .3, .7, .36, .52), .85), .3), g.mix(e, g.sub(1, rm), 1.), g.add(g.mul(flake, -.012), g.add(g.mul(rm, .02), g.mul(s, .012)))
def cut_steel(g, tone=(.50, .50, .49)): # off the machine: fine tool marks, a film of oil, first spots of rust
    x, y, z = g.xyz; r = g.do('SQRT', g.add(g.mul(x, x), g.mul(y, y))); rings = g.do('SINE', g.mul(r, 62.)); a, f = g.fog(4, 6, .6), g.fog(.4, 3, stretch=(1, 1, .3)); oil = g.sub(1, g.ramp(g.hollow(1.5), .30, .92)); c = g.mix(a, tuple(v * .82 for v in tone), tone); c = g.mix(g.mul(oil, .4), c, (.045, .036, .028)); spot = g.mul(g.ramp(g.fog(2.2, 8, .7, 0, 5.), .60, .68), .7); c = g.mix(spot, c, (.17, .075, .035)); e = g.edge(.07); c = g.mix(e, c, (.72, .71, .69))
    return c, g.mix(e, g.mix(spot, g.ramp(g.add(a, g.mul(rings, .05)), .3, .7, .24, .40), .7), .2), g.sub(1, g.ramp(spot, .25, .45)), g.add(g.mul(rings, .0035), g.mul(f, .006))
def black_steel(g): # the forged body between hub and rim
    a, f = g.fog(4, 7, .65), g.fog(.35, 4); c = g.mix(a, (.030, .030, .033), (.095, .093, .092)); rc, rm = rust(g, g.ramp(g.fog(4, 6, .7, .8, 6.), .55, .78, 0, .5), 26.); c = g.mix(rm, c, rc); e = g.mul(g.edge(.12), g.ramp(g.fog(1, 4), .36, .5)); c = g.mix(e, c, (.42, .41, .40)); return c, g.mix(e, g.mix(rm, .55, .85), .32), g.ramp(e, .4, .6), g.add(g.mul(f, .035), g.mul(a, .05))
def painted(tone, chips=.5, dust=.35, metal=0.): # enamel over cast metal, chipped at the edges, dust and oil in the corners; metal=1: a metallic coat, bare steel where it is worn
    def make(g):
        a, f = g.fog(8, 6, .6), g.fog(.6, 5, .6); c = g.mix(a, tuple(v * .84 for v in tone), tuple(min(1, v * 1.08) for v in tone)); w = g.top(g.ramp(g.add(g.mul(g.edge(.20), .75), g.mul(g.fog(1.1, 7, .7, off=3), .62)), .72, .80), g.mul(g.ramp(g.fog(2.2, 9, .75, off=9), .655, .675), chips)); deep = g.sub(1, g.ramp(g.hollow(1.8), .25, .9)); c = g.mix(g.mul(deep, .32), c, (.035, .029, .022)); streak = g.ramp(g.fog(2.4, 5, .6, 0, 2., (1, 1, 4)), .5, .72); c = g.mix(g.mul(streak, dust), c, (.17, .145, .11)); c = g.mix(w, c, g.mix(g.fog(.8, 4), (.14, .06, .03), (.36, .34, .32)) if not metal else g.mix(g.fog(.8, 4), (.30, .29, .28), (.52, .51, .49)))
        return c, g.mix(w, g.add(g.ramp(a, .3, .7, .34, .46), g.mul(streak, .22)), .55 if not metal else .36), g.ramp(w, .4, .6) if not metal else 1., g.add(g.mul(f, .012), g.mul(w, -.022))
    return make
def plain_(tone, k=.6, metal=0., grain_=.01, size=.4, dirt=.6):
    def make(g):
        a, f = g.fog(5, 6), g.fog(size, 4); c = g.mix(a, tuple(v * .8 for v in tone), tone); deep = g.sub(1, g.ramp(g.hollow(1.2), .25, .9)); c = g.mix(g.mul(deep, dirt, .45), c, (.03, .026, .021)); return c, g.ramp(a, .3, .7, k * .85, min(1, k * 1.15)), metal, g.mul(f, grain_)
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
def three(m): cast((-.3, -6.1, 0), .004, m); cast((.4, 6.1, 0), pi - .004, m); cast((.6, .2, 6.75), .006, m)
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
MACHINE = (.058, .060, .065) # the black metallic of the machines: steel.REAL['paint']
@good('Motor')
def f(): # an induction motor: ribbed housing, end shields, fan cowl, terminal box, foot, shaft with its key
    paint_ = stuff('motorpaint', painted(MACHINE, .5, .12, 1.)); cz = 9.4; ax = (1, 0, 0); x0, x1 = -9.2, 9.6
    turned((x0, 0, cz), [(7.0, 0), (7.0, x1 - x0)], paint_, ax, 40)
    for i in range(30):
        a = 2 * pi * i / 30
        if sin(a) < -.80 or sin(a) > .86: continue
        k = len(parts); solid([(x, y * (1 if z < 0 else .62), z) for x in (x0 + .5, x1 - .5) for y, z in ((-.24, -1), (.24, -1), (.24, .95), (-.24, .95))], [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0), (0, 1, 2, 3), (7, 6, 5, 4)], paint_, 40.); moved(k, Matrix.Translation((0, 0, cz)) @ Matrix.Rotation(a - pi / 2, 4, 'X') @ Matrix.Translation((0, 0, 7.6)))
    turned((x1 - .3, 0, cz), [(8.3, 0), (8.5, .2), (8.5, 1.6), (8.2, 1.95), (6.2, 2.5), (5.2, 3.3), (3.4, 3.5), (3.2, 4.1), (2.0, 4.15)], paint_, ax, 40)
    turned((x0 + .3, 0, cz), [(8.3, 0), (8.5, .2), (8.5, 1.3), (8.2, 1.5)], paint_, (-1, 0, 0), 40)
    def cowl(g): # sheet metal with slots for the air
        c, r, m, h = painted(MACHINE, .4, .12, 1.)(g); x, y, z = g.xyz; z = g.sub(z, cz); d = g.do('SQRT', g.add(g.mul(y, y), g.mul(z, z))); a = g.do('ARCTAN2', y, z); face = g.ramp(x, -14.35, -14.55); slot = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(g.do('FRACT', g.mul(d, .92)), .5)), .27, .23), g.ramp(g.do('ABSOLUTE', g.sub(g.do('FRACT', g.mul(a, 6 / 2 / pi)), .5)), .43, .41)); hole = g.mul(face, slot, g.ramp(d, 2.0, 2.05), g.ramp(d, 7.0, 6.95)); return g.mix(hole, c, (.004, .004, .004)), g.mix(hole, r, .9), g.mix(hole, m, 0), g.add(h, g.mul(hole, -.22))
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
    tin_ = stuff('zinc', lambda g: (lambda s, a: (g.mix(g.ramp(g.hollow(1.), .3, .9, .2, 0), g.mix(s, (.43, .44, .45), (.50, .51, .52)), (.07, .06, .05)), g.ramp(s, .1, .9, .36, .43), .95, g.mul(a, .012)))(g.cells(1.3, out=1), g.fog(.5, 3)), .10); rub = stuff('seal', plain_((.020, .020, .021), .75, 0., .012))
    turned((0, 0, 0), [(3.0, .55), (3.2, .15), (8.2, .15), (8.6, 0), (9.7, 0), (9.95, .25), (9.95, 1.8), (9.75, 1.95), (9.3, 1.6)], tin_, n=56)
    turned((0, 0, 20.6), [(9.3, .3), (9.75, 0), (9.95, .15), (9.95, 1.75), (9.7, 2.0), (8.6, 2.0), (8.3, 1.75), (7.3, 1.75), (7.0, 2.0), (5.0, 2.0), (4.8, 1.8), (4.5, -3.0)], tin_, n=56); turned((0, 0, 17.6), [(4.55, 0), (.01, .02)], stuff('deep', plain_((.006, .006, .006), .9)), n=32)
    R_ = [(5.35 + .0, 2.0), (5.35, 3.4), (5.6, 3.75), (6.5, 3.75), (6.75, 3.4), (6.75, 2.0)]; turned((0, 0, 20.6), R_, rub, n=48); o = parts[-1]; import bmesh; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[q for q in b.faces if len(q.verts) > 4], context='FACES'); b.to_mesh(o.data); b.free()
    pipe([(5.36 * cos(2 * pi * i / 40), 5.36 * sin(2 * pi * i / 40), 23.2) for i in range(41)], .5, rub, 6)
    for z in (6.3, 11.2, 16.1): pipe([(9.12 * cos(2 * pi * i / 44), 9.12 * sin(2 * pi * i / 44), z) for i in range(45)], .13, tin_, 4)
    for i in range(16): a = 2 * pi * (i + .5) / 16; pipe([(9.25 * cos(a), 9.25 * sin(a), 1.6), (9.25 * cos(a), 9.25 * sin(a), 20.9)], .13, tin_, 4)

if __name__ == '__main__': run()
