"""Stag and doe: the CC0 animals of Cestmir Dammer (Art/oga, kelgar.org) with a coat of real hair.
Same bones, size and clips as prep_animals.py gives (Idle, Look, Eat, Run) and Die besides, so they take the place of the old ones.
What is new: the body is rounded, every hair of the coat is drawn into the pictures along the way it grows, locks of hair stand
off the body (long at the throat, short elsewhere), the antlers are of a true size and brown.
Run: python Art/blender/animals.py [-- Stag] ; writes Art/genesis/animals/<Name>.glb; --look renders /tmp/animals/<Name>.png too."""
import bpy, sys, io, math
import numpy as np, cv2
from pathlib import Path
from mathutils import Vector
from PIL import Image
from scipy.spatial import cKDTree
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent)); import pelt
ART = Path(__file__).resolve().parents[1]; OUT = ART / 'genesis/animals'; OUT.mkdir(parents=True, exist_ok=True)
SIZE = 2048
# tones: dark, middle, light of the coat; antlers: how much of their old size is left
WHO = {
    'Stag': dict(file='deer1', body='Body', head='Head', pics={'Body': 'body', 'Head': 'head', 'Antlers': 'deer-antlers.png'}, antlers=.80, mane=.42,
                 tones=((26, 19, 14), (104, 77, 54), (188, 163, 130)), look='LookAround.000'),
    'Doe': dict(file='doe', body='body', head='head', pics={'body': 'doe-body', 'head': 'doe-head'}, antlers=0, mane=.0,
                tones=((34, 25, 18), (122, 92, 65), (190, 163, 128)), look='LookAround.000'),
}
rng = np.random.default_rng(5)

def picture(name):  # as an RGB array, top row first
    i = bpy.data.images[name]; w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a)
    return (np.clip(a.reshape(h, w, 4)[::-1, :, :3], 0, 1) * 255).astype(np.uint8)
def graded(a, tones, own=.18):  # the old picture's light and dark, in the colours of a real coat
    a = a.astype(np.float32); L = a @ np.array([.35, .5, .15], np.float32); lo, hi = np.percentile(L, [1, 99]); t = np.clip((L - lo) / (hi - lo), 0, 1)
    c = np.stack([np.interp(t, [0, .5, 1], [q[k] for q in tones]) for k in range(3)], -1); same = L[..., None] + (a - L[..., None]) * .5
    return np.clip(c * (1 - own) + same * own, 0, 255)
def material(name, colour, normal=None, rough=.8):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = .25
    def tex(a, what, data):
        p = Path('/tmp/animals'); p.mkdir(exist_ok=True); p /= f'{what}.jpg'; Image.fromarray(a).save(p, quality=90); i = bpy.data.images.load(str(p)); i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; i.pack()
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = i; return t
    if isinstance(colour, tuple): b.inputs['Base Color'].default_value = (*colour, 1)
    else: nt.links.new(tex(colour, name, False).outputs[0], b.inputs['Base Color'])
    if normal is not None: n = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex(normal, name + '_N', True).outputs[0], n.inputs['Color']); nt.links.new(n.outputs[0], b.inputs['Normal'])
    return m

class Skin:  # a mesh at rest as arrays: places, normals, picture places, weights and which way the hair runs
    def __init__(s, o):
        me = o.data; me.calc_loop_triangles(); s.o = o; n = len(me.vertices)
        s.V = np.empty(n * 3); me.vertices.foreach_get('co', s.V); s.V = s.V.reshape(-1, 3); s.N = np.empty(n * 3); me.vertices.foreach_get('normal', s.N); s.N = s.N.reshape(-1, 3)
        s.T = np.array([t.vertices for t in me.loop_triangles]); loops = np.array([t.loops for t in me.loop_triangles]); uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uv); s.UV = uv.reshape(-1, 2)[loops]
        s.names = [g.name for g in o.vertex_groups]; s.W = np.zeros((n, len(s.names)))
        for v in me.vertices:
            for g in v.groups: s.W[v.index, g.group] = g.weight
        s.W /= np.maximum(s.W.sum(1, keepdims=True), 1e-6); s.leg = s.W[:, [i for i, q in enumerate(s.names) if 'leg' in q.lower() and '.' in q]].sum(1) if s.names else np.zeros(n)
        a, b, c = (s.V[s.T[:, k]] for k in range(3)); s.area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    def spots(s, count, weight=None):  # random places: triangle, corner shares
        w = s.area * (1 if weight is None else weight); t = rng.choice(len(s.T), count, p=w / w.sum()); u = np.sqrt(rng.random(count)); v = rng.random(count); return t, np.stack([1 - u, u * (1 - v), u * v], 1)
    def at(s, A, t, q): return (A[s.T[t]] * (q[..., None] if A.ndim > 1 else q)).sum(1)
    def near(s, P, far):  # picture places a little way off along the body: colours run into one another, without a line
        if not hasattr(s, 'tree'): t, q = s.spots(60000); s.tree, s.where = cKDTree(s.at(s.V, t, q)), (s.UV[t] * q[..., None]).sum(1)
        return s.where[s.tree.query(P + rng.normal(0, 1, P.shape) * np.array([.3, 1, .6]) * far)[1]]
    def flow(s, P, N, leg):  # back and down; on the legs straight down
        d = np.stack([np.sign(P[:, 0]) * .12, np.full(len(P), .9), np.full(len(P), -.45)], 1); d = d * (1 - leg[:, None]) + np.array([0, .12, -1.]) * leg[:, None]
        d += rng.normal(0, .13, d.shape); d -= N * (d * N).sum(1, keepdims=True); return d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)

def coat(s, old, count, long, bare, horn=None, mix=.16, paint=None):  # draws every hair into the picture; gives colour and normal pictures. bare: places without hair (nose), horn: the hooves; paint(P, N): the colours straight from the place
    base = cv2.resize(old.astype(np.uint8), (SIZE, SIZE), interpolation=cv2.INTER_CUBIC); soft = cv2.GaussianBlur(base, (0, 0), 3); img = base.copy(); high = np.full((SIZE, SIZE), 110, np.uint8)
    t, q = s.spots(count); P, N, leg = s.at(s.V, t, q), s.at(s.N, t, q), s.at(s.leg, t, q); D = s.flow(P, N, leg); keep = ~bare(P); L = long * rng.uniform(.6, 1.3, count) * (1 - .45 * leg)
    a, b, c = (s.V[s.T[t][:, k]] for k in range(3)); e1, e2 = b - a, c - a; g11, g12, g22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1); d1, d2 = (D * e1).sum(1), (D * e2).sum(1); det = np.maximum(g11 * g22 - g12 ** 2, 1e-12)
    x, y = (g22 * d1 - g12 * d2) / det, (g11 * d2 - g12 * d1) / det; U = s.UV[t]; duv = (x[:, None] * (U[:, 1] - U[:, 0]) + y[:, None] * (U[:, 2] - U[:, 0])) * L[:, None]; uv = (U * q[..., None]).sum(1)
    px = lambda u: np.stack([u[:, 0], 1 - u[:, 1]], 1) * SIZE; A, step = px(uv), np.stack([duv[:, 0], -duv[:, 1]], 1) * SIZE; far = np.linalg.norm(step, axis=1); step *= np.minimum(1, 70 / np.maximum(far, 1e-6))[:, None]; B = A + step
    tone = rng.normal(1, .17, count); ij = np.clip(px(s.near(P, mix)).astype(int), 0, SIZE - 1); col = np.clip(soft[ij[:, 1], ij[:, 0]] * tone[:, None], 0, 255)
    if paint: col = np.clip(paint(P + rng.normal(0, mix * .5, P.shape), N) * tone[:, None], 0, 255)
    if horn: at = horn(P); col[at] = np.array([44, 35, 28]) * tone[at, None]
    h = np.clip(125 + (tone - 1) * 260 + rng.normal(0, 25, count), 20, 255)
    A8, B8 = (A * 16).astype(int), (B * 16).astype(int)
    for i in np.flatnonzero(keep):
        p, r = tuple(A8[i].tolist()), tuple(B8[i].tolist()); cv2.line(img, p, r, col[i].tolist(), 1, cv2.LINE_AA, 4); cv2.line(high, p, r, float(h[i]), 1, cv2.LINE_AA, 4)
    img = cv2.addWeighted(img, .85, base, .15, 0); H = cv2.GaussianBlur(high.astype(np.float32), (0, 0), .8); gx, gy = cv2.Sobel(H, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(H, cv2.CV_32F, 0, 1) / 8; k = .035; n = np.dstack([-gx * k, gy * k, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return img, ((n * .5 + .5) * 255).astype(np.uint8)

def locks(s, mat, count, length, weight, wide=.028, lie=.22, bend=True):  # hair that stands off: tapered blades, both sides, coloured by the coat they run over; bend: with a joint in the middle, for long hair
    t, q = s.spots(count, weight); P, N, leg = s.at(s.V, t, q), s.at(s.N, t, q), s.at(s.leg, t, q); N /= np.linalg.norm(N, axis=1, keepdims=True); L = length(P) * rng.uniform(.6, 1.25, count) * (1 - .5 * leg); D = s.flow(P, N, leg); uv = (s.UV[t] * q[..., None]).sum(1)
    uv = np.where((L > .3)[:, None], s.near(P, .25), uv); S = np.cross(D, N) * (wide * rng.uniform(.6, 1.2, count))[:, None]; up = rng.uniform(.3, 1.7, count) * lie; f = lambda k, h: P - N * .012 + (D * k + N * h * up[:, None]) * L[:, None]
    down = np.array([0, 0, -1.]) * (L * np.clip(L - .15, 0, 1))[:, None]; r = P - N * .012
    if bend: m, e = f(.5, .75) + down * .3, f(1., 1.) + down; V = np.stack([r - S, r + S, m + S * .75, m - S * .75, e], 1); tri = np.array([[0, 1, 2], [0, 2, 3], [3, 2, 4]])
    else: V = np.stack([r - S, r + S, f(1., 1.)], 1); tri = np.array([[0, 1, 2]])
    c, z = V.shape[1], len(tri); back = V - N[:, None] * .003; V = np.concatenate([V.reshape(-1, 3), back.reshape(-1, 3)]); n = count * c; F = (np.arange(count)[:, None, None] * c + tri).reshape(-1, 3)
    nn = np.cross(V[F[0::z, 1]] - V[F[0::z, 0]], V[F[0::z, 2]] - V[F[0::z, 0]]); flip = np.repeat((nn * N).sum(1) < 0, z); F[flip] = F[flip][:, ::-1]; F = np.concatenate([F, F[:, ::-1] + n])   # the blade's face looks away from the body
    me = bpy.data.meshes.new('locks'); me.from_pydata(V.tolist(), [], F.tolist()); o = bpy.data.objects.new('locks', me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); l = me.uv_layers.new(name='UVMap'); U = np.repeat(uv, c, 0); U = np.concatenate([U, U]); l.data.foreach_set('uv', U[F.reshape(-1)].ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(F)); NN = np.repeat(N, c, 0); me.normals_split_custom_set_from_vertices(np.concatenate([NN, NN]).tolist())
    W = s.at(s.W, t, q); groups = [o.vertex_groups.new(name=g) for g in s.names]
    for j, g in enumerate(groups):
        for k in np.flatnonzero(W[:, j] > .02): b = int(k) * c; g.add([b + i for i in range(c)] + [n + b + i for i in range(c)], float(W[k, j]), 'REPLACE')
    return o

def make(name, look):
    w = WHO[name]; bpy.ops.wm.open_mainfile(filepath=str(ART / f'oga/{w["file"]}/{w["file"]}.blend')); sc = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    old = {k: picture(v) for k, v in w['pics'].items()}
    for o in list(bpy.data.objects):
        if o != arm and o.parent != arm: bpy.data.objects.remove(o)
    parts = {o.name: o for o in bpy.data.objects if o != arm}; print(name, {k: (o.matrix_world.to_scale()[0], len(o.data.vertices)) for k, o in parts.items()})
    arm.data.pose_position = 'REST'; mats = {}
    for k, o in parts.items():
        o.animation_data_clear(); uvs = o.data.uv_layers; stay = next((u.name for u in uvs if u.active_render), uvs[0].name)
        for q in [u.name for u in uvs if u.name != stay]: uvs.remove(uvs[q])
        uvs[0].name = 'UVMap'; mod = o.modifiers.new('round', 'SUBSURF'); mod.levels = 1 if k != 'Eyes' else 2
        with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_move_to_index(modifier='round', index=0); bpy.ops.object.modifier_apply(modifier='round')
        o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); o.data.materials.clear()
    if 'Horns' in parts:
        V = parts['Horns'].data.vertices; root = Vector((0, sum(v.co.y for v in V if v.co.z < min(q.co.z for q in V) + .25) / max(1, sum(1 for v in V if v.co.z < min(q.co.z for q in V) + .25)), min(q.co.z for q in V)))
        for v in V: v.co = root + (v.co - root) * w['antlers']
        a = old['Antlers'].astype(np.float32); L = a.mean(2, keepdims=True); L = (L - L.min()) / (L.max() - L.min()); parts['Horns'].data.materials.append(material(name + 'Antlers', np.clip(np.array([48, 33, 22]) + L * np.array([150, 128, 98]), 0, 255).astype(np.uint8), rough=.6))
    if name == 'Stag':  # his back sagged between withers and rump
        for v in parts['Body'].data.vertices:
            k = max(0, 1 - abs(v.co.y - .05) / 1.3); v.co.z += .13 * k * k * (3 - 2 * k) * min(1, max(0, (v.co.z - 3.1) / .7))
    eye = pelt.sockets(parts['Head'], parts.pop('Eyes'), .062, (.90, -.42, .08), wide=64, up=36, low=30, tilt=10, reach=2.2, sink=.60, gaze=(.86, -.50, .04)); body, head = Skin(parts['Body']), Skin(parts['Head']); lo = body.V[:, 2].min(); nose = head.V[:, 1].min()
    hoof = lambda P: P[:, 2] < lo + .2
    skin, face = graded(old[w['body']], w['tones']), pelt.shrunk(graded(old[w['head']], w['tones'], .3)); far_ = eye.near(head.V[head.T].mean(1)) > 2.; T = head.T, head.UV, head.area; head.T, head.UV, head.area = head.T[far_], head.UV[far_], head.area[far_]; seen = pelt.seen(head, face); seen = pelt.rimmed(eye, pelt.opened(eye, seen, (138, 112, 84)) if name == 'Stag' else seen); tip = head.V[head.V[:, 1].argmin(), 2]; seen = pelt.snout(seen, nose, tip) if name == 'Doe' else seen; head.T, head.UV, head.area = T
    face = pelt.fine(head, seen, np.clip(cv2.resize(face.astype(np.float32), (SIZE, SIZE), interpolation=cv2.INTER_CUBIC), 0, 255).astype(np.uint8), lambda P: (eye.near(P) < (4.6 if name == 'Stag' else 3.)) | ((P[:, 1] < nose + .3) & (name == 'Doe')))
    skin = pelt.shaded(body, skin, lambda P, N: 1 - .34 * np.clip((.20 - np.abs(P[:, 0])) / .16, 0, 1) * np.clip((N[:, 2] - .35) / .4, 0, 1) * (P[:, 2] > lo + 2.) + .26 * np.clip((-N[:, 2] - .15) / .5, 0, 1) * np.clip((P[:, 2] - lo - 1.9) / .4, 0, 1))   # darker along the spine, paler below
    cb, nb = coat(body, skin, 260000, .10, lambda P: P[:, 2] < -99, hoof); ch, nh = coat(head, face, 200000, .05, lambda P: (P[:, 1] < nose + .13) | (eye.near(P) < 1.2), mix=.012)
    mb, mh, wet = material(name + 'Body', cb, nb), material(name + 'Head', ch, nh), material(name + 'Skin', ch, nh, rough=.4); parts['Body'].data.materials.append(mb); m = parts['Head'].data.materials; m[0], m[1] = mh, wet; ball = material(name + 'Eyes', pelt.iris(inner=(74, 47, 28), outer=(40, 25, 16), pupil=.30, slot=1.9, edge=.80), rough=.04)
    for p in parts['Head'].data.polygons: p.material_index = 1 if p.material_index == 1 or p.center.y < nose + .10 else 0
    # how long the hair is: the throat and neck longest, then the belly's line and the rump, the back short
    def long(P):
        neck = np.clip((-P[:, 1] - 1.2) / .6, 0, 1) * np.clip((P[:, 2] - 2.4) / .5, 0, 1); under = np.clip((-1.7 - P[:, 1]) / .9 + (3.9 - P[:, 2]) / 1.6, 0, 1); return .12 + w['mane'] * neck * (.35 + .65 * under) + .05 * np.clip((2.6 - P[:, 2]) / .5, 0, 1) + .10 * np.clip((P[:, 1] - 1.95) / .2, 0, 1) * (P[:, 2] > 3.)
    mid = body.V[body.T].mean(1); high = mid[:, 2] > lo + 1.; far = (long(mid) > .22) & high; leg = body.leg[body.T].mean(1) > .5; mh_ = head.V[head.T].mean(1); hw = (mh_[:, 1] > nose + .42) & (eye.near(mh_) > 1.7); colour = pelt.seen(body, skin); fur = pelt.Fur(name, 30, .72, .85, 1.05); lie = pelt.lie(body), pelt.lie(head)
    fur.grow(body, 4600, long, (high & ~far & ~leg) * 1., colour, lie[0], width=.085, lift=.15, roll=.35, sink=.0045); fur.grow(body, 1100, lambda P: long(P) * .6, (high & leg) * 1., colour, lie[0], width=.05, lift=.12, steps=1, sink=.0045)
    if far.any(): fur.grow(body, 2600 if w['mane'] else 300, long, far * 1., colour, lie[0], width=.10, lift=.24, roll=.5, sink=.0045)
    fur.grow(head, 2200, lambda P: .035 + .035 * np.clip((P[:, 1] - nose - .5) / .5, 0, 1), hw * 1., lambda P, N: seen(P, N) * 1.13, lie[1], width=.030, lift=.09, steps=1, sink=.001); hair = [fur.done()[0]] + pelt.balls(eye, ball)
    for h in hair: m = h.modifiers.new('Armature', 'ARMATURE'); m.object = arm; h.parent = arm; h.matrix_parent_inverse = parts['Body'].matrix_parent_inverse.copy(); h.matrix_basis = parts['Body'].matrix_basis.copy()
    allp = list(parts.values()) + hair
    with bpy.context.temp_override(active_object=allp[0], selected_objects=allp, selected_editable_objects=allp): bpy.ops.object.join()
    o = allp[0]; o.name = o.data.name = 'SK_' + name; arm.data.pose_position = 'POSE'
    clips = {'Idle.000': 'Idle', w['look']: 'Look', 'Eat.001': 'Eat', 'Run': 'Run', 'Die.000': 'Die'}
    for a in list(bpy.data.actions):
        if a.name in clips: a.name = 'tmp_' + a.name
        else: bpy.data.actions.remove(a)
    for a in bpy.data.actions: a.name = clips[a.name[4:]]
    arm.animation_data.action = bpy.data.actions['Idle']; sc.frame_set(0); o.data.calc_loop_triangles(); print('WW', name, len(o.data.loop_triangles), 'triangles', [m.name for m in o.data.materials])
    if look: return arm, o
    bpy.ops.export_scene.gltf(filepath=str(OUT / f'{name}.glb'), export_format='GLB', export_image_format='JPEG', export_jpeg_quality=88, export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True, export_anim_single_armature=True)
    return arm, o

def shot(arm, o, path, clip='Idle', frame=0, view=(1, -.75, .22), zoom=1., res=(1000, 900), aim=None, samples=40):
    sc = bpy.context.scene; arm.animation_data.action = bpy.data.actions[clip]; sc.frame_set(frame); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); P = np.array([e.matrix_world @ v.co for v in e.data.vertices]); lo, hi = P.min(0), P.max(0); c = Vector((lo + hi) / 2) if aim is None else Vector(aim); size = float(np.linalg.norm(hi - lo)) if aim is None else 2.
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = False; sc.render.film_transparent = False; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = *res, 100; sc.view_settings.view_transform = 'AgX'
    if 'Ground' not in bpy.data.objects:
        wd = bpy.data.worlds.new('W'); sc.world = wd; wd.use_nodes = True; b = wd.node_tree.nodes['Background']; b.inputs[0].default_value = (.55, .68, .9, 1); b.inputs[1].default_value = .9
        l = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); l.data.energy = 4; l.data.angle = .03; l.data.color = (1, .93, .82); l.rotation_euler = (.75, .25, .9); sc.collection.objects.link(l)
        bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, lo[2])); g = bpy.context.object; g.name = 'Ground'; g.data.materials.append(material('ground', (.13, .15, .07), rough=1)); cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70
    cam = sc.camera; d = Vector(view).normalized(); cam.location = c + d * size * 1.75 / zoom; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.render.image_settings.file_format = 'JPEG' if str(path).endswith('jpg') else 'PNG'; sc.render.filepath = str(path); bpy.ops.render.render(write_still=True)

if __name__ == '__main__':
    args = [a for a in sys.argv[sys.argv.index('--') + 1:]] if '--' in sys.argv else []; look = 'look' in args
    for n in [a for a in args if a in WHO] or WHO:
        arm, o = make(n, look)
        if look: shot(arm, o, f'/tmp/animals/{n}.png'); shot(arm, o, f'/tmp/animals/{n}_run.png', 'Run', 5, view=(1, .1, .12))
