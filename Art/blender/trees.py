"""Pines and saplings light enough for the game, from Poly Haven's scans of millions of triangles.
    python Art/blender/trees.py [-- PineA ...]     (after Tools/fetch_polyhaven.py)
Each pair of needles becomes one opaque pointed blade of about the same area, so nothing has to be cut out by a mask; twigs, cones and trunk are thinned.
The trunk's material has "trunk" or "bark" in its name: Tools/tree_sockets.py and Tools/notch_fx.py find it by that."""
import json, math, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
from scipy.ndimage import distance_transform_edt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]; SRC, OUT, MADE = ROOT / 'Art/polyhaven', ROOT / 'Art/genesis/found', ROOT / 'Art/polyhaven/made'; MADE.mkdir(exist_ok=True); only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
#        scan, which, share of needles kept, times as wide, share left of twigs / branches / trunk, place
TREES = {'PineA': ('pine_tree_01', 0, .27, 1.9, .022, .6, .5), 'PineB': ('pine_tree_01', 1, .46, 1.65, .034, .8, .5), 'PineC': ('pine_tree_01', 2, .31, 1.85, .025, .7, .8),
         'PineYoungA': ('pine_sapling_medium', 0, .36, 1.8, .020, .7, 1.), 'PineYoungB': ('pine_sapling_medium', 1, .48, 1.6, .028, .8, 1.), 'PineYoungC': ('pine_sapling_medium', 2, .58, 1.5, .034, 1., 1.),
         'FirYoungA': ('fir_sapling_medium', 0, .75, 1.5, .15, 1., 1.), 'FirYoungB': ('fir_sapling_medium', 1, 1., 1.3, .25, 1., 1.), 'FirYoungC': ('fir_sapling_medium', 2, 1., 1.3, .25, 1., 1.)}
def read(kind):
    d = SRC / kind; g = json.load(open(d / f'{kind}.gltf')); B = [np.memmap(d / b['uri'], 'u1', 'r') for b in g['buffers']]
    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; c = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]; t = {5126: 'f4', 5125: 'u4', 5123: 'u2'}[a['componentType']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); return np.frombuffer(B[v['buffer']][o:o + a['count'] * c * np.dtype(t).itemsize].tobytes(), t).reshape(-1, c)
    def one(p): V, U = acc(p['attributes']['POSITION']), acc(p['attributes']['TEXCOORD_0']); return np.c_[V[:, 0], -V[:, 2], V[:, 1]], np.c_[U[:, 0], 1 - U[:, 1]], acc(p['indices']).reshape(-1, 3).astype('i8')      # z up
    return g, one
def tones(kind, part, needles): # the scan's pictures; black between the needles is filled from their edge, or the far mips go dark
    res = '1k' if 'medium' in kind or kind == 'fir_tree_01' else '2k'; made = []
    for k in ('diff', 'nor_gl', 'arm'):
        p = SRC / kind / 'textures' / f'{kind}_{part}_{k}_{res}.jpg'
        if not p.exists(): p = next((SRC / kind / 'textures').glob(f'{kind}_{part}_{k}*'))
        if needles:
            q = MADE / f'{kind}_{part}_{k}.jpg'
            if not q.exists():
                im = Image.open(p).convert('RGB'); d = np.asarray(Image.open(SRC / kind / 'textures' / p.name.replace(f'_{k}_', '_diff_')).convert('RGB').resize(im.size)); hole = d.max(-1) < 34; a = np.asarray(im); a = np.clip(a * (np.array((1.35, 1.55, 1.2) if 'pine' in kind else (1.05, 1.15, .95)) if k == 'diff' else 1.), 0, 255).astype('u1'); i = distance_transform_edt(hole, return_distances=False, return_indices=True); Image.fromarray(a[i[0], i[1]]).save(q, quality=93)
            p = q
        made.append(p)
    return made
def surface(kind, part, name, needles=False):
    m = bpy.data.materials.new('GX_' + name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; f = tones(kind, part, needles)
    def tex(p, data): n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(str(p)); n.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return n.outputs['Color']
    t.links.new(tex(f[0], False), b.inputs['Base Color']); m.use_backface_culling = not needles
    if needles: b.inputs['Roughness'].default_value = .6; return m      # a blade of three corners: its own normals say more than a picture
    n = t.nodes.new('ShaderNodeNormalMap'); t.links.new(tex(f[1], True), n.inputs['Color']); t.links.new(n.outputs[0], b.inputs['Normal']); s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(tex(f[2], True), s.inputs[0]); t.links.new(s.outputs['Green'], b.inputs['Roughness']); return m
def mesh(name, V, U, I, mat, normals=None):
    used, ix = np.unique(I, return_inverse=True); ix = ix.reshape(-1, 3); me = bpy.data.meshes.new(name); me.from_pydata(V[used].tolist(), [], ix.tolist()); me.materials.append(mat); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', U[used][ix].ravel().astype('f')); me.polygons.foreach_set('use_smooth', [True] * len(ix))
    if normals is not None: me.normals_split_custom_set_from_vertices(normals[used].tolist())
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def fewer(o, k):
    if k >= 1: return o
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=.0002); bpy.ops.object.mode_set(mode='OBJECT'); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = k; bpy.ops.object.modifier_apply(modifier='d'); return o
def tree(name, kind, which, share, wide, k_twig, k_branch, k_trunk):
    g, one = read(kind); rng = np.random.default_rng(which + 5); objs = []; mats = {}; young = 'medium' in kind; nice = ('Pine' if 'pine' in kind else 'Fir') + ('Young' if young else '')
    for p in g['meshes'][which]['primitives']:
        part = g['materials'][p['material']]['name'][len(kind) + 1:]; V, U, I = one(p)
        if 'twig' in part:
            m = mats.setdefault('twig', surface(kind, part, nice + 'Needles', True)); A = V[I]; area = np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1) / 2; n = len(V)
            k, lab = connected_components(coo_matrix((np.ones(len(I) * 2, 'u1'), (np.r_[I[:, 0], I[:, 1]], np.r_[I[:, 1], I[:, 2]])), (n, n)), False); T = lab[I[:, 0]]; tris = np.bincount(T, minlength=k); ca = np.bincount(T, area, k); hi, lo = np.full(k, -9.), np.full(k, 9.); mid = np.stack([np.bincount(lab, V[:, i], k) for i in range(3)], 1) / np.bincount(lab, minlength=k)[:, None]
            far = np.zeros(k); d = np.linalg.norm(V - mid[lab], axis=1); np.maximum.at(far, lab, d)
            needle = (tris <= 30) & (far > .018); keep = needle & (rng.random(k) < share); order = np.lexsort((d, lab)); last = np.r_[np.flatnonzero(np.diff(lab[order])), n - 1]; a = order[last]          # the vertex farthest from the middle: one end
            e = np.linalg.norm(V - V[a][lab], axis=1); order = np.lexsort((e, lab)); b = order[np.r_[np.flatnonzero(np.diff(lab[order])), n - 1]]          # and the other
            # the foot is the end with brown sheath: up in the picture, for the lying ones to the right
            lying = np.abs(U[a][:, 0] - U[b][:, 0]) > np.abs(U[a][:, 1] - U[b][:, 1]); swap = np.where(lying, U[a][:, 0] < U[b][:, 0], U[a][:, 1] < U[b][:, 1])
            if 'fir' in kind: swap[:] = False
            foot, tip = V[np.where(swap, b, a)], V[np.where(swap, a, b)]; c = np.flatnonzero(keep); L = tip[c] - foot[c]; ln = np.linalg.norm(L, axis=1, keepdims=True); order = np.lexsort((area, T)); big = order[np.r_[np.flatnonzero(np.diff(T[order])), len(T) - 1]]; bt = np.zeros(k, 'i8'); bt[T[big]] = big; bt = bt[c]; N = np.cross(A[bt, 1] - A[bt, 0], A[bt, 2] - A[bt, 0]); side = np.cross(N, L); side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
            w = np.clip(ca[c][:, None] / ln * (1. if 'pine' in kind else .55) * wide, .003, .016); base = foot[c] + L * .04; P = np.stack([base - side * w / 2, base + side * w / 2, tip[c]], 1).reshape(-1, 3); uv = U[I[bt]]; uv = uv.mean(1, keepdims=True) * .5 + uv * .5
            cen = V.mean(0); out = P - np.array((cen[0], cen[1], 0)); out[:, 2] = 0; out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-6; clump = P - np.repeat(foot[c], 3, 0); clump /= np.linalg.norm(clump, axis=1, keepdims=True) + 1e-6; nn = out * .55 + np.array((0, 0, .6)) + clump * .5; nn /= np.linalg.norm(nn, axis=1, keepdims=True)
            objs.append(mesh('needles', P, uv.reshape(-1, 2), np.arange(len(P)).reshape(-1, 3), m, nn)); wood = ~needle & (tris > 30); objs.append(fewer(mesh('twigs', V, U, I[wood[T]], m), k_twig))
        elif 'trunk' in part: objs.append(fewer(mesh('trunk', V, U, I, surface(kind, 'trunk_b' if part.endswith('b') else 'trunk_a', nice + ('Trunk' if part.endswith('a') else 'Trunk' + part[-1].upper()))), k_trunk))
        else: # branches, and the bare dead ones; on a sapling the stem too
            m = mats.get('bark') or mats.setdefault('bark', surface(kind, 'branches' if 'fir' in kind and young else 'bark', nice + 'Bark')); objs.append(fewer(mesh('bark', V, U, I, m), k_branch))
    stem = next((o for o in objs if o.name.startswith('trunk')), None)
    if stem and 'pine' in kind: # the scan's crown is thin: the same branches once more, turned about the trunk, which stands nearly straight
        P = np.array([v.co for v in stem.data.vertices]); zs = np.linspace(3, P[:, 2].max() - .3, 12); mids = np.array([P[np.abs(P[:, 2] - z) < .4].mean(0)[:2] for z in zs]); c = mids[4:].mean(0); print('WW axis off by', np.abs(mids[4:] - c).max().round(2)); turn = 1.9 + which * .5
        for o in [o for o in objs if o is not stem]:
            n = o.copy(); n.data = o.data.copy(); sc.collection.objects.link(n); C = Vector((c[0], c[1], 0)); M = __import__('mathutils').Matrix; n.matrix_world = M.Translation(C) @ M.Rotation(turn, 4, 'Z') @ M.Translation(-C); objs.append(n)
        bpy.context.view_layer.update()
    count = {o.name: len(o.data.polygons) for o in objs}; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = 'GX_' + name
    foot = [v.co for v in o.data.vertices if v.co.z < .4]; low = min(v.z for v in foot); cx, cy = (sum(v[i] for v in foot) / len(foot) for i in (0, 1)); o.data.transform(__import__('mathutils').Matrix.Translation((-cx, -cy, 0)))
    print('WW', name, len(o.data.polygons), count, 'size', [round(v, 2) for v in o.dimensions], 'low', round(low, 2), [m.name for m in o.data.materials], flush=True); return o
if __name__ == '__main__':
    info = {}
    for name, how in TREES.items():
        if only and name not in only: continue
        [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; [bpy.data.materials.remove(m) for m in list(bpy.data.materials)]; o = tree(name, *how)
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.export_scene.gltf(filepath=str(OUT / f'GX_{name}.glb'), export_format='GLB', use_selection=True, export_yup=True, export_image_format='JPEG', export_jpeg_quality=88, export_animations=False)
        big = not 'Young' in name; info[name] = {'place': 'pine wood, sandy ridges' if big else 'edges and clearings' if 'Pine' in name else 'fir wood, young growth', 'bump': 'trunk', 'axe': big, 'note': 'two sided needles, no mask; its own normals: import them, do not compute', 'triangles': len(o.data.polygons)}
    full = json.load(open(OUT / 'models.json')); full.update(info); (OUT / 'models.json').write_text('{\n' + ',\n'.join(f' {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in full.items()) + '\n}\n')
