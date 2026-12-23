"""Rabbit and white hare: the CC0 rabbit of Cestmir Dammer (Art/oga/rabbit, kelgar.org) with a coat of real hair, by the way of animals.py.
Same bones, size and clips as prep_animals.py gives (Idle, Look, Run, Jump) and Die besides, so they take the place of the old one.
Rabbit: brown and grey, rust at the nape, pale belly, the tail white below. Hare: its winter coat, white with black tips to the ears.
Run: python Art/blender/hare.py [-- Hare] ; writes Art/genesis/animals/<Name>.glb; look renders /tmp/animals/<Name>.jpg too."""
import sys, bpy, cv2
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import animals as A
from animals import ART, OUT, SIZE, Skin, coat, locks, material, picture, shot

CLIPS = {'Sitting.000': 'Idle', 'Guarding': 'Look', 'Running': 'Run', 'Jump': 'Jump', 'Dying.000': 'Die'}
ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
ears = lambda P: ease((P[:, 2] - 9.9) / .5) * (P[:, 1] < -8.3)
face = lambda P: ease((-10.2 - P[:, 1]) / 1.2) * (1 - ears(P))

class Pelt(Skin):
    def __init__(s, o):
        super().__init__(o); s.leg = s.W[:, [i for i, n in enumerate(s.names) if n[:-2] in ('FrontLeg', 'FrontPaw', 'BackLeg', 'BackPaw') or n.startswith('BackLeg')]].sum(1)
    def flow(s, P, N, leg):  # as on the deer, but up the ears
        d = np.stack([np.sign(P[:, 0]) * .12, np.full(len(P), .9), np.full(len(P), -.35)], 1); d = d * (1 - leg[:, None]) + np.array([0, .1, -1.]) * leg[:, None]
        e = ears(P)[:, None]; d = d * (1 - e) + np.stack([np.sign(P[:, 0]) * .42, np.full(len(P), .17), np.full(len(P), .9)], 1) * e
        d += A.rng.normal(0, .15, d.shape); d -= N * (d * N).sum(1, keepdims=True); return d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)

def filled(a):  # the picture's black surroundings take the colour of the nearest fur, so that no seam is dark
    out = (cv2.erode((a.max(2) > 24).astype(np.uint8), np.ones((5, 5))) == 0).astype(np.uint8); _, lab = cv2.distanceTransformWithLabels(out, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ok = out == 0; table = np.zeros((lab.max() + 1, 3), np.uint8); table[lab[ok]] = a[ok]; return table[lab]

def muzzle(c, P):  # the bare nose and the split lip under it
    tip = P[np.argmin(P[:, 1])]; y = P[:, 1] - tip[1]; x, z = np.abs(P[:, 0]), P[:, 2] - tip[2]; c = c.copy()
    k = ease((.36 - x - .5 * np.clip(-z, 0, 1)) / .12) * ease((.32 - np.abs(z - .1)) / .1) * (y < .6); lip = ease((.075 - x) / .04) * (z < -.1) * (z > -.75) * (y < .9); nostril = (np.hypot(x - .2, (z - .12) * 1.6) < .1) * (y < .6)
    for q, to in ((k, (112, 78, 70)), (lip, (62, 42, 38)), (nostril, (28, 18, 16))): c = c * (1 - q[:, None]) + np.array(to, float) * q[:, None]
    return c
def winter(P, N):  # white, a little cream; grey-brown is left on the brow and the back of the ears, their tips are black
    c = np.tile(np.array([226., 222, 213]), (len(P), 1)); mix = lambda c, k, to: c * (1 - k[:, None]) + np.array(to, float) * k[:, None]
    c = mix(c, .28 * ease((N[:, 2] - .2) / .8) * (P[:, 1] > -10), (196, 186, 170)); c = mix(c, .35 * face(P) * ease((P[:, 2] - 9.) / 1.2), (168, 150, 128)); c = mix(c, .3 * ears(P), (178, 164, 146))
    inner = ears(P) * (N[:, 1] < -.25) * (P[:, 2] < 13.4); c = mix(c, .4 * inner, (206, 168, 150)); return mix(c, ease((P[:, 2] - 13.35) / .35) * (P[:, 1] < -8.3), (24, 21, 19))

def split(o, loose):  # the picked loose parts of the mesh as an object of their own
    import bmesh
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c)
    for q, kill in ((o, loose), (c, ~loose)):
        b = bmesh.new(); b.from_mesh(q.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.verts[i] for i in np.flatnonzero(kill)], context='VERTS'); b.to_mesh(q.data); b.free()
    return c

def make(name, look):
    white = name == 'Hare'; bpy.ops.wm.open_mainfile(filepath=str(ART / 'oga/rabbit/rabbit.blend'), use_scripts=False); sc = bpy.context.scene; A.rng = np.random.default_rng(8)
    arm = bpy.data.objects['Armature']; o = bpy.data.objects['Rabbit']; old = filled(picture('rabbot-skinn'))
    for q in list(bpy.data.objects):
        if q not in (arm, o): bpy.data.objects.remove(q)
    arm.data.pose_position = 'REST'; o.animation_data_clear(); me = o.data
    for u in [u.name for u in me.uv_layers if u.name != 'UVMap']: me.uv_layers.remove(me.uv_layers[u])
    me.materials.clear(); part = np.arange(len(me.vertices)); E = np.empty(len(me.edges) * 2, int); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2)
    while True:  # loose parts: every point takes the lowest number among its neighbours
        was = part.copy(); np.minimum.at(part, E[:, 0], was[E[:, 1]]); np.minimum.at(part, E[:, 1], part[E[:, 0]])
        if (was == part).all(): break
    n = np.bincount(part, minlength=len(part))[part]; eye = n == 19
    whisk = split(o, n < 19); eyes = split(o, eye[n >= 19])
    a, d = np.array([.67, -10.4, 9.75]), np.array([2.22, .86, 4.69]); d /= np.linalg.norm(d)   # ears a little narrower, eyes a little larger
    V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); side = np.where(V[:, :1] < 0, -1, 1) * np.array([[1, 0, 0]]) + np.array([[0, 1, 1]])
    W = V * side - a; axis = (W @ d)[:, None] * d; k = ears(V)[:, None]; W = axis + (W - axis) * (1 - .24 * k); o.data.vertices.foreach_set('co', ((W + a) * side).ravel())
    for sx in (-1, 1):
        q = [v for v in eyes.data.vertices if v.co.x * sx > 0]; c = sum((v.co for v in q), q[0].co * 0) / len(q)
        for v in q: v.co = c + (v.co - c) * 1.16
    for q, lv in ((o, 2), (eyes, 1)):
        m = q.modifiers.new('round', 'SUBSURF'); m.levels = lv
        with bpy.context.temp_override(object=q, active_object=q): bpy.ops.object.modifier_move_to_index(modifier='round', index=0); bpy.ops.object.modifier_apply(modifier='round')
        q.data.polygons.foreach_set('use_smooth', [True] * len(q.data.polygons))
    eyes.data.materials.append(material(name + 'Eyes', (.016, .008, .004), rough=.05)); whisk.data.materials.append(material(name + 'Whiskers', (.5, .47, .42) if white else (.12, .1, .08), rough=.5))
    s = Pelt(o); nose = s.V[:, 1].min()
    small = lambda P: 1 - .62 * np.maximum(face(P), ears(P))
    bare = lambda P: np.zeros(len(P), bool)
    old = cv2.resize(old, (SIZE, SIZE), interpolation=cv2.INTER_CUBIC)
    t, q = s.spots(400000, (s.V[s.T].mean(1)[:, 1] < nose + 1.) * 1.); P = s.at(s.V, t, q); uv = (s.UV[t] * q[..., None]).sum(1); x, y = np.clip((uv * [1, -1] + [0, 1]) * SIZE, 0, SIZE - 1).astype(int).T
    snout = lambda a: a.__setitem__((y, x), np.clip(muzzle(a[y, x].astype(float), P), 0, 255).astype(np.uint8))
    if white:  # the ground under the hairs is white too
        g = old.astype(np.float32).mean(2, keepdims=True); old = np.clip(205 + (g - cv2.GaussianBlur(g[..., 0], (0, 0), 25)[..., None]) * .35 + np.array([4, 0, -9]), 0, 255).astype(np.uint8)
    c, nm = coat(s, old, 330000, .42, bare, mix=.09 if not white else .3, paint=(lambda P, N: muzzle(winter(P, N), P)) if white else None); snout(c); mat = material(name + 'Body', c, nm, rough=.9); me.materials.append(mat)
    mid = s.V[s.T].mean(1); on = (1 - .75 * s.leg[s.T].mean(1)) * (1 - .97 * face(mid)) * (1 - .93 * ears(mid)); tail = mid[:, 1] > 3.3
    long = lambda P: .5 * small(P) + .5 * ease((P[:, 1] - 3.2) / .4) * (P[:, 2] > 5.5) + .22 * ease((P[:, 1] + 8.5) / -1.) * (1 - face(P)) * (1 - ears(P))
    hair = [locks(s, mat, 17000, long, on + .8 * tail, wide=.042, lie=.13, bend=False), locks(s, mat, 1500, lambda P: np.full(len(P), .2), np.maximum(ears(mid), face(mid) * (mid[:, 1] > nose + 1.3)), wide=.03, lie=.15, bend=False)]
    for h in hair: m = h.modifiers.new('Armature', 'ARMATURE'); m.object = arm; h.parent = arm; h.matrix_parent_inverse = o.matrix_parent_inverse.copy(); h.matrix_basis = o.matrix_basis.copy()
    allp = [o, eyes, whisk] + hair
    with bpy.context.temp_override(active_object=o, selected_objects=allp, selected_editable_objects=allp): bpy.ops.object.join()
    o.name = o.data.name = 'SK_' + name; arm.data.pose_position = 'POSE'
    for a in list(bpy.data.actions):
        if a.name in CLIPS: a.name = 'tmp_' + a.name
        else: bpy.data.actions.remove(a)
    for a in bpy.data.actions: a.name = CLIPS[a.name[4:]]
    arm.animation_data.action = bpy.data.actions['Idle']; sc.frame_set(0); o.data.calc_loop_triangles(); print('WW', name, len(o.data.loop_triangles), 'triangles', [a.name for a in bpy.data.actions], [m.name for m in o.data.materials])
    if not look: bpy.ops.export_scene.gltf(filepath=str(OUT / f'{name}.glb'), export_format='GLB', export_image_format='JPEG', export_jpeg_quality=88, export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True, export_anim_single_armature=True)
    return arm, o

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; look = 'look' in args
    for n in [a for a in args if a != 'look'] or ('Rabbit', 'Hare'):
        arm, o = make(n, look)
        if look: shot(arm, o, f'/tmp/animals/{n}.jpg', view=(1, -.8, .25), res=(720, 720), samples=16, zoom=1.15); shot(arm, o, f'/tmp/animals/{n}_run.jpg', 'Look', 100, view=(.35, -1, .12), res=(720, 720), samples=16, zoom=1.15)
