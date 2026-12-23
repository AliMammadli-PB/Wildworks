"""What lies near the lens in the film's last shots, for Blender: Art/film/Wood.blend.
    python Art/blender/wood.py      (after Tools/fetch_polyhaven.py and nature.py)
Wood_Floor: 6 x 6 m of wood floor with its own relief, level in the middle, sinking at its rim; Z 0 is its middle. Wood_Litter: roots, moss, twigs, leaves, cones and
fallen needles on it, same origin. Wood_Branch1-3: branches cut from a scanned fir, every needle a blade, foot at the origin, pointing along +X."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import trees
from trees import *
from mathutils import Matrix
FILM = ROOT / 'Art/film'; keep = []
def take(o, name): o.name = o.data.name = 'Wood_' + name; o.data.materials.update(); keep.append(o); o.hide_render = False; return o
def scan(kind, node):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(SRC / kind / f'{kind}.gltf')); new = [q for q in bpy.data.objects if q not in old]; g = next(q for q in new if q.type == 'MESH' and q.name.startswith(node)); w = g.matrix_world.copy(); g.parent = None; g.data.transform(w); g.matrix_world = Matrix(); [bpy.data.objects.remove(q) for q in new if q is not g]; return g
def box(o): V = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); return V.min(0), V.max(0)
for i, (c, long) in enumerate((('a', 2.0), ('b', 1.7), ('c', 1.4))): # a small fir lying down and pressed flat is what a branch of a big one is
    o = scan('fir_sapling', 'fir_sapling_' + c); lo, hi = box(o); k = long / (hi[2] - lo[2]); o.data.transform(Matrix.Diagonal((k, k, k * .42, 1)) @ Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Translation((0, 0, -lo[2])))
    for v in o.data.vertices: x = v.co.x / long; v.co.z -= .16 * long * x * x
    take(o, f'Branch{i + 1}')
def bring(file, name):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(OUT / f'GX_{file}.glb')); new = [q for q in bpy.data.objects if q not in old]; g = next(q for q in new if q.type == 'MESH' and q.name.startswith('GX_')); w = g.matrix_world.copy(); g.parent = None; g.data.transform(w); g.matrix_world = __import__('mathutils').Matrix(); [bpy.data.objects.remove(q) for q in new if q is not g]; return take(g, name)
for file, name in [(f'{a}Clump{i}', f'{b}{i}') for a, b in (('Moss', 'Moss'), ('Sorrel', 'Sorrel')) for i in (1, 2, 3)] + [('RootGround1', 'Root1'), ('RootGround2', 'Root2')]: bring(file, name)
for kind, node, name in [('dry_branches_medium_01', f'dry_branches_medium_01_{c}', f'Twigs{i}') for i, c in enumerate('abc', 1)] + [('bark_debris_01', f'bark_debris_01_{c}', f'Bark{i}') for i, c in enumerate('abcd', 1)]:
    o = scan(kind, node); lo, hi = box(o); d = hi - lo; m = Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2] if d[2] < max(d) else -(lo[2] + hi[2]) / 2)); o.data.transform(m)
    if d[2] == max(d): o.data.transform(Matrix.Translation((0, 0, min(d[0], d[1]) / 2)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    k = 90000 / len(o.data.polygons)
    if k < 1: fewer(o, k)
    take(o, name)
# one atlas, brought in many times: keep the first of each picture (told by its bytes) and of each material with the same pictures
first = {}
for q in list(bpy.data.images):
    if q.packed_file: b = hash(q.packed_file.data[:]) ; (q.user_remap(first[b]) if b in first else first.setdefault(b, q))
first = {}
for q in list(bpy.data.materials): b = (q.name.split('.')[0], tuple(sorted(n.image.name for n in q.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image))) if q.use_nodes else q.name; (q.user_remap(first[b]) if b in first else first.setdefault(b, q))
# the ground between: leaves and needles, its own height lifts it a little
S_ = ROOT / 'Art/island/surfaces'; g = bpy.data.materials.new('GX_WoodGround'); g.use_nodes = True; t = g.node_tree; b = t.nodes['Principled BSDF']; co = t.nodes.new('ShaderNodeTexCoord'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 2.1,) * 3; t.links.new(co.outputs['Object'], mp.inputs[0])
def tex(p, data): n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(str(p)); n.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; t.links.new(mp.outputs[0], n.inputs[0]); return n.outputs['Color']
big = t.nodes.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = .35; t.links.new(co.outputs['Object'], big.inputs['Vector']); two = t.nodes.new('ShaderNodeMix'); two.data_type = 'RGBA'; rmp = t.nodes.new('ShaderNodeMapRange'); rmp.inputs[1].default_value, rmp.inputs[2].default_value = .44, .60; t.links.new(big.outputs[0], rmp.inputs[0]); t.links.new(rmp.outputs[0], two.inputs[0])
t.links.new(tex(S_ / 'forest_ground_06_c.jpg', False), two.inputs[6]); t.links.new(tex(S_ / 'forest_leaves_02_c.jpg', False), two.inputs[7]); dim = t.nodes.new('ShaderNodeHueSaturation'); dim.inputs['Saturation'].default_value = .8; dim.inputs['Value'].default_value = .62; t.links.new(two.outputs[2], dim.inputs['Color']); t.links.new(dim.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .85; sep = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(tex(S_ / 'forest_ground_06_arh.jpg', True), sep.inputs[0]); bump = t.nodes.new('ShaderNodeBump'); bump.inputs['Distance'].default_value = .03; t.links.new(sep.outputs['Blue'], bump.inputs['Height']); t.links.new(bump.outputs[0], b.inputs['Normal'])
# the piece of floor: 3 cm between points, hummocks, and the picture's own height
rng = np.random.default_rng(6); from mathutils import noise; hp = np.asarray(Image.open(S_ / 'forest_ground_06_arh.jpg').convert('RGB'))[..., 2].astype('f') / 255
def level(x, y):
    r = math.hypot(x, y); hum = .11 * noise.noise(Vector((x * .55 + 3, y * .55, 1))) + .05 * noise.noise(Vector((x * 1.7, y * 1.7, 4))); edge = max(0, r - 2.35); return hum * min(1, max(0, (r - .5) / 1.1)) - .16 * edge ** 1.6 + .008 * noise.noise(Vector((x * 6, y * 6, 2)))
n = 241; ax = np.linspace(-3, 3, n); W, f = [], []
for y in ax:
    for x in ax: u, v = x / 2.1 % 1, y / 2.1 % 1; W.append((x, y, level(x, y) + (hp[int((1 - v) * (len(hp) - 1)), int(u * (len(hp) - 1))] - .5) * .035))
f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)]; me = bpy.data.meshes.new('floor'); me.from_pydata(W, [], f); me.polygons.foreach_set('use_smooth', [True] * len(f)); me.materials.append(g); fl = bpy.data.objects.new('floor', me); sc.collection.objects.link(fl); lie = []
kinds = {q.name[5:]: q for q in keep if not q.name.startswith(('Wood_Fir', 'Wood_Branch'))}; M = __import__('mathutils').Matrix; have = []
def lay(names, count, inner, outer, size, apart, sink=.01):
    for _ in range(count):
        for _ in range(40):
            a, r = rng.uniform(0, 6.283), math.sqrt(rng.uniform((inner / outer) ** 2, 1)) * outer; x, y = r * math.cos(a), r * math.sin(a)
            if all(math.hypot(x - q[0], y - q[1]) > apart + q[2] for q in have): break
        else: continue
        have.append((x, y, apart * .5)); q = kinds[names[rng.integers(len(names))]].copy(); q.data = q.data.copy(); sc.collection.objects.link(q); e = .12; nrm = Vector((level(x - e, y) - level(x + e, y), level(x, y - e) - level(x, y + e), 2 * e)).normalized(); k = rng.uniform(*size); q.data.transform(M.Translation((x, y, level(x, y) - sink)) @ nrm.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ M.Rotation(rng.uniform(0, 6.283), 4, 'Z') @ M.Scale(k, 4)); lie.append(q)
lay(['Root1', 'Root2'], 5, 1.5, 2.5, (.9, 1.25), .75, .05); lay(['Moss1', 'Moss2', 'Moss3'], 44, .8, 2.8, (.6, 1.3), .2, .015); lay(['Sorrel1', 'Sorrel2', 'Sorrel3'], 9, 1.2, 2.8, (.8, 1.15), .28); have.clear(); lay(['Twigs1', 'Twigs2', 'Twigs3'], 11, .8, 2.8, (.35, .75), .3, .012); lay(['Bark1', 'Bark2', 'Bark3', 'Bark4'], 26, .5, 2.8, (.35, .8), .12, .006)
m_ = bpy.data.materials.new('GX_FallenNeedles'); m_.use_nodes = True; b_ = m_.node_tree.nodes['Principled BSDF']; b_.inputs['Roughness'].default_value = .7; at = m_.node_tree.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'Col'; m_.node_tree.links.new(at.outputs[0], b_.inputs['Base Color']); V_, f, C = [], [], []; tone = np.array([(.19, .095, .035), (.27, .15, .06), (.12, .065, .03), (.10, .12, .035)])
for i in range(70000): # fir needles, two centimetres, brown; thicker in the hollows
    x, y = rng.uniform(-2.7, 2.7, 2); z = level(x, y)
    if rng.random() > .75 - z * 7: continue
    a = rng.uniform(0, 6.283); L = rng.uniform(.012, .024); d = np.array((math.cos(a), math.sin(a), rng.normal(0, .22))) * L / 2; s_ = np.array((-math.sin(a), math.cos(a), 0)) * .0011; c = np.array((x, y, z + (hp[int((1 - y / 2.1 % 1) * (len(hp) - 1)), int((x / 2.1 % 1) * (len(hp) - 1))] - .5) * .035 + .004)); q = len(V_); V_ += [c - d - s_ * .6, c - d + s_ * .6, c + s_, c + d, c - s_]; f.append((q, q + 1, q + 2, q + 3, q + 4)); C.append(tone[rng.choice(4, p=(.4, .3, .22, .08))] * rng.uniform(.7, 1.25))
me = bpy.data.meshes.new('needles'); me.from_pydata([tuple(v) for v in V_], [], f); me.materials.append(m_); me.uv_layers.new(name='UVMap'); ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); ca.data.foreach_set('color', np.c_[np.repeat(np.array(C), 5, 0), np.ones(len(C) * 5)].ravel().astype('f')); nd = bpy.data.objects.new('needles', me); sc.collection.objects.link(nd); lie.append(nd)
bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in lie]; bpy.context.view_layer.objects.active = nd; bpy.ops.object.join(); keep[:] = [q for q in keep if q.name.startswith('Wood_Branch')]; take(fl, 'Floor'); take(nd, 'Litter')
for m in bpy.data.materials: # the sun comes through needles and leaves
    if m.name.startswith(('GX_Undergrowth', 'GX_FirNeedles', 'GX_PineNeedles', 'GX_FirYoungNeedles', 'GX_PineYoungNeedles')):
        t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Transmission Weight'].default_value = 0; out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); tr, mx = t.nodes.new('ShaderNodeBsdfTranslucent'), t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .32; t.links.new(b.inputs['Base Color'].links[0].from_socket, tr.inputs['Color']); t.links.new(b.outputs[0], mx.inputs[1]); t.links.new(tr.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], out.inputs['Surface'])
[bpy.data.objects.remove(q) for q in list(bpy.data.objects) if q not in keep]; [bpy.ops.outliner.orphans_purge(do_recursive=True) for _ in range(3)]
for q in keep: print('WW', q.name, len(q.data.polygons), [round(x, 2) for x in q.dimensions])
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(FILM / 'Wood.blend'), compress=True)
