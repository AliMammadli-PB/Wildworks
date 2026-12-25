"""The wood and the shore: scanned firs, ferns, moss, roots and rocks (Poly Haven, CC0) on a ground of our own; the lighthouse is our own work."""
from craft import *
PH = os.environ.get('WWPROPS', '/tmp/w/ph/m'); _lib = {}
def kit(name, only=None):
    """The parts of a scanned set, kept out of the picture, to be put down many times."""
    if name not in _lib or any(o.name not in D.objects for o in _lib[name][:1]):
        old = set(D.objects); f = next(x for x in os.listdir(os.path.join(PH, name)) if x.endswith('.gltf')); bpy.ops.import_scene.gltf(filepath=os.path.join(PH, name, f)); new = [o for o in D.objects if o not in old]; _lib[name] = [o for o in new if o.type == 'MESH' and (not only or any(k in o.name for k in only))]
        for o in new: o.hide_render = True; o.hide_viewport = False
        for o in new:
            if o not in _lib[name]: D.objects.remove(o)
    return _lib[name]
def put(o, at, turn=(0, 0, 0), scale=1.):
    q = D.objects.new(o.name + '_i', o.data); pic().collection.objects.link(q); q.location = at; q.rotation_euler = [math.radians(v) for v in turn]; q.scale = [scale] * 3; return q
def height(x, y, bumps=1.): return bumps * (.10 * np.sin(x * .9 + 1.3) * np.cos(y * .7) + .045 * np.sin(x * 2.3 + y * 1.7) + .02 * np.sin(x * 5.1 - y * 4.3))
def ground(size=14., cells=420, flat=lambda x, y: 0 * x, tile=1.7, deep=.05, dark=1.):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=cells, y_subdivisions=cells, size=size); o = bpy.context.object; me = o.data; n = len(me.vertices); c = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3); c[:, 2] = height(c[:, 0], c[:, 1]) * (1 - flat(c[:, 0], c[:, 1])); img = D.images.load(os.path.join(FABRIC, 'ground', 'disp.jpg')); w, h = img.size; px = np.empty(w * h * 4, 'f'); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)[..., 0]; c[:, 2] += (px[(c[:, 1] / tile % 1 * h).astype(int) % h, (c[:, 0] / tile % 1 * w).astype(int) % w] - .5) * deep; me.vertices.foreach_set('co', c.ravel()); me.shade_smooth(); m = D.materials.new('Ground'); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; b = N['Principled BSDF']; g = N.new('ShaderNodeNewGeometry'); s = N.new('ShaderNodeVectorMath'); s.operation = 'SCALE'; s.inputs[3].default_value = 1 / tile; L(g.outputs['Position'], s.inputs[0])
    for k, raw in (('col', 0), ('rough', 1), ('disp', 1)):
        i = N.new('ShaderNodeTexImage'); i.image = D.images.load(os.path.join(FABRIC, 'ground', k + '.jpg'), check_existing=True); i.image.colorspace_settings.name = 'Non-Color' if raw else 'sRGB'; L(s.outputs[0], i.inputs[0])
        if k == 'col': v = N.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; v.inputs[3].default_value = dark; L(i.outputs[0], v.inputs[0]); L(v.outputs[0], b.inputs['Base Color'])
        elif k == 'rough': L(i.outputs[0], b.inputs['Roughness'])
        else: u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .7; u.inputs['Distance'].default_value = .02; L(i.outputs[0], u.inputs['Height']); L(u.outputs[0], b.inputs['Normal'])
    me.materials.append(m); from mathutils.bvhtree import BVHTree; T = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()); return o, lambda x, y: (T.ray_cast(Vector((x, y, 50)), Vector((0, 0, -1)))[0] or Vector((x, y, 0))).z
def scatter(parts, n, area, z, rng, size=(.8, 1.2), keep=lambda x, y: True, sink=0., tilt=6):
    k = 0
    for _ in range(n * 20):
        if k >= n: break
        x, y = rng.uniform(*area[0]), rng.uniform(*area[1])
        if keep(x, y): put(rng.choice(parts), (x, y, z(x, y) - sink), (rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), rng.uniform(0, 360)), rng.uniform(*size)); k += 1
def mossy(z, rng, n, area, keep=lambda x, y: True):
    """Cushions of moss: many small tufts set closely on low mounds."""
    parts = kit('moss_01'); 
    for _ in range(n):
        for _ in range(30):
            x, y = rng.uniform(*area[0]), rng.uniform(*area[1])
            if keep(x, y): break
        r = rng.uniform(.10, .26)
        for _ in range(int(2600 * r * r * 4)): a, d = rng.uniform(0, 6.283), r * math.sqrt(rng.random()); px, py = x + math.cos(a) * d, y + math.sin(a) * d; put(rng.choice(parts), (px, py, z(px, py) - .006 + .03 * (1 - (d / r) ** 2) * r / .2), (rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(0, 360)), rng.uniform(1.0, 1.7))
def trunk(x, y, r, high, z, rng, bark):
    a = np.linspace(0, 2 * np.pi, 40, endpoint=False); lean = rng.uniform(-.03, .03), rng.uniform(-.03, .03); rows = []
    for t in np.linspace(0, 1, 30): h = t * high; R = r * (1 - .35 * t) * (1 + .55 * math.exp(-h / .22) * (1 + .35 * np.sin(a * 5 + x * 9))) * (1 + .03 * np.sin(a * 3 + h * 2)); rows.append(np.c_[x + lean[0] * h + np.cos(a) * R, y + lean[1] * h + np.sin(a) * R, np.full(40, z(x, y) - .1 + h)])
    o = loft('Trunk', rows, bark, True, False, 1); me = o.data; u = me.uv_layers.new(name='UV'); li = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', li); i, j = li // 40, li % 40; f = np.arange(len(li)) % 4; jj = np.where((j == 0) & ((f == 1) | (f == 2)), 40, j); u.data.foreach_set('uv', np.c_[jj / 40 * max(1, round(6.283 * r / .5)), i / 29 * high / .9].astype('f').ravel()); return o
def bark_look(dark=1.):
    m = D.materials.new('Bark'); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; b = N['Principled BSDF']; c = N.new('ShaderNodeTexCoord')
    for k, raw in (('col', 0), ('rough', 1), ('disp', 1)):
        i = N.new('ShaderNodeTexImage'); i.image = D.images.load(os.path.join(FABRIC, 'bark', k + '.jpg'), check_existing=True); i.image.colorspace_settings.name = 'Non-Color' if raw else 'sRGB'; L(c.outputs['UV'], i.inputs[0])
        if k == 'col': v = N.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; v.inputs[3].default_value = dark; L(i.outputs[0], v.inputs[0]); L(v.outputs[0], b.inputs['Base Color'])
        elif k == 'rough': L(i.outputs[0], b.inputs['Roughness'])
        else: u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = 1; u.inputs['Distance'].default_value = .03; L(i.outputs[0], u.inputs['Height']); L(u.outputs[0], b.inputs['Normal'])
    return m
def haze(at, size, dense, rgb=(.80, .86, .92)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at); o = bpy.context.object; o.scale = size; m = D.materials.new('Haze'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); v = t.nodes.new('ShaderNodeVolumeScatter'); v.inputs['Color'].default_value = (*rgb, 1); v.inputs['Density'].default_value = dense; v.inputs['Anisotropy'].default_value = .5; q = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(v.outputs[0], q.inputs['Volume']); o.data.materials.append(m); return o
def paint(name, base, band, line):
    """White lacquer with a coloured band along the hull, faint panel seams, rivets, soot and dirt."""
    m = D.materials.new(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; b = N['Principled BSDF']; c = N.new('ShaderNodeTexCoord'); s = N.new('ShaderNodeSeparateXYZ'); L(c.outputs['Object'], s.inputs[0])
    def M(op, a, b_=None, clamp=False):
        k = N.new('ShaderNodeMath'); k.operation = op; k.use_clamp = clamp
        for i, x in enumerate((a, b_)):
            if x is None: continue
            if isinstance(x, (int, float)): k.inputs[i].default_value = x
            else: L(x, k.inputs[i])
        return k.outputs[0]
    def mix(f, a, b_): k = N.new('ShaderNodeMix'); k.data_type = 'RGBA'; L(f, k.inputs[0]); [L(x, k.inputs[i]) if not isinstance(x, tuple) else setattr(k.inputs[i], 'default_value', (*x, 1)) for i, x in ((6, a), (7, b_))]; return k.outputs[2]
    zc = M('ADD', s.outputs[2], M('MULTIPLY', s.outputs[1], -.035)) if line is not None else None; col = base
    if line is not None:
        f = M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', zc, line)), .085); col = mix(f, base, band); f2 = M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', zc, line - .125)), .016); col = mix(f2, col, band)
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3.; n.inputs['Detail'].default_value = 9; n.inputs['Roughness'].default_value = .7; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2.2, .5, 2.2); L(c.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], n.inputs[0]); d = M('MULTIPLY', M('SUBTRACT', n.outputs[0], .5), 1.6, True); col = mix(d, col, (.17, .15, .12)); L(col, b.inputs['Base Color'])
    seams = None
    for ax, step in ((1, .62), (2, .38)): p = M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('DIVIDE', s.outputs[ax], step)), .5)); k = M('LESS_THAN', p, .006 / step * .5); seams = k if seams is None else M('MAXIMUM', seams, k)
    u = N.new('ShaderNodeBump'); u.invert = True; u.inputs['Strength'].default_value = .5; u.inputs['Distance'].default_value = .003; L(seams, u.inputs['Height']); L(u.outputs[0], b.inputs['Normal']); r = N.new('ShaderNodeMapRange'); r.inputs[3].default_value, r.inputs[4].default_value = .22, .55; L(n.outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs['Roughness']); b.inputs['Coat Weight'].default_value = .4; return m
def lighthouse(at, high=26., lit=True):
    """An old tower of white lime with rust runs, a gallery and a lantern."""
    m = paint('Lime', (.62, .61, .57), (.36, .06, .04), None); dark = simple('Iron', (.05, .045, .04), .6, .5); glass = simple('LanternGlass', (.2, .22, .22), .1); a = np.linspace(0, 2 * np.pi, 64, endpoint=False); R = lambda q: [np.c_[np.cos(a) * r, np.sin(a) * r, np.full(64, z)] + np.array(at) for r, z in q]; h = high
    loft('Tower', R([(h * .135, 0), (h * .132, h * .02), (h * .118, h * .15), (h * .098, h * .4), (h * .085, h * .62), (h * .078, h * .78), (h * .082, h * .80), (h * .105, h * .815), (h * .105, h * .83)]), m, True, True, 1); loft('Lantern', R([(h * .058, h * .83), (h * .058, h * .92)]), glass, True, True, 0); loft('Dome', R([(h * .070, h * .918), (h * .068, h * .93), (h * .045, h * .965), (h * .012, h * .985), (h * .004, h * 1.03)]), dark, True, True, 1)
    for i in range(12): t = i / 12 * 6.283; cord('Bar', np.array([[math.cos(t) * h * .060, math.sin(t) * h * .060, z] for z in (h * .83, h * .92)]) + np.array(at), h * .0016, dark); cord('Rail', np.array([[math.cos(t) * h * .102, math.sin(t) * h * .102, z] for z in (h * .83, h * .868)]) + np.array(at), h * .0010, dark)
    for z in (.85, .868): cord('Rail', np.c_[np.cos(np.r_[a, 0]) * h * .102, np.sin(np.r_[a, 0]) * h * .102, np.full(65, h * z)] + np.array(at), h * .0009, dark)
    for z in (.2, .42, .64): r = h * (.135 - .075 * z); bpy.ops.mesh.primitive_cube_add(size=1, location=(at[0], at[1] - r + .02 * h * .5, at[2] + h * z)); o = bpy.context.object; o.scale = (h * .022, h * .02, h * .04); o.data.materials.append(dark)
    if lit: lens_(np.array(at) + [0, 0, h * .875], h * .018, (1, .80, .50, 60), True)
