"""Rauf and Nigar in the rowing boat, for the end of the story: one still mesh, the boat with them.
  blender -b -P Art/blender/friends.py      after Tools/fetch_polyhaven.py and Tools/fetch_ambientcg.py; writes Art/genesis/found/GX_Friends.glb
The boat is places.py's; the bodies are MakeHuman's base body (CC0) under our own clothes, as film.py dresses them. X forward, Z up, waterline at 0."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import film
from film import garment, body, tree, on, strap, patch_, cloth, plastic, metal, once_, skeleton, M, BLUE_, ORANGE_
from places import *
rowboat = pieces['Rowboat']
pieces.clear()

BUDGET = 23500 # triangles of a person
def skin(): return once_('skin', lambda: flat('Skin', (.42, .225, .14), .55))
def eye(): return once_('eye', lambda: flat('Eye', (.62, .60, .56), .2))
def iris(): return once_('iris', lambda: flat('Iris', (.035, .02, .012), .15))
def hair(): return once_('hair', lambda: cloth('Hair', (.10, .075, .06), .5, 'rough_linen'))

def dress(color, name, woman):
    """The clothes on the standing body, in metres, joined into one"""
    before = len(parts); coat = cloth('Jacket' + name, tuple(c / m * .86 for c, m in zip(color, (145, 171, 205)))); pants = cloth('Trousers', (.42, .36, .26)); glove = cloth('GloveHide', (.62, .62, .7), .5, 'brown_leather'); wool = cloth('Cap' + name, (.62, .50, .34) if woman else (.20, .21, .24), .4); scarf = cloth('Scarf', (.30, .26, .24), .4)
    _, _, B, _ = body()
    jk = garment(lambda p, k: (k in ('trunk', 'arm') and p[2] > .865) or (k == 'head' and p[2] < 1.445), .022, coat, .011, 6, 1, 'jacket', fold=(8, 8, 15))
    tr = garment(lambda p, k: k in ('leg', 'trunk') and .13 < p[2] < .985, .013, pants, .009, 5, 1, 'trousers', fold=(9, 9, 13)); T = tree([jk, tr])
    waist = [on(T, (.26 * cos(a), .30 * sin(a), .885), .003)[0] * 100 for a in [i * 2 * pi / 32 for i in range(33)]]; pipe(waist, 1.7, scarf, 8, (.3, 12), flat_=1.9)
    strap(T, [(.3, 0, 1.42), (.3, 0, 1.25), (.3, 0, 1.05), (.3, 0, .90)], 1.0, plastic(), .001, 8); [(patch_(T, s * .085, 1.20, .105, .12, coat, .007), patch_(T, s * .085, 1.255, .115, .035, coat, .012)) for s in (1, -1)]
    # the head: a face, a wool cap to the brows with its turned edge, a scarf up to the chin, hair
    garment(lambda p, k: k == 'head' and p[2] > 1.42 and p[0] > -.03, .0004, skin(), 0, 0, 0, 'face', thick=0)
    for s in 'LR':
        c = Vector(B['eye.' + s][0]); lump(lambda d: M(c) + d * 1.25, eye(), (16, 12)); f = Vector((.98, 0, -.03)).normalized(); lump(lambda d: M(c) + f * 1.02 + d * .52, iris(), (12, 8))
    F = tree([p for p in parts if p.name.startswith('face')])
    for s in (1, -1): strap(F, [(.17, s * .014, 1.574), (.17, s * .030, 1.579), (.15, s * .050, 1.573)], .7, hair(), .0005, 4, thick=.15)
    garment(lambda p, k: k == 'head' and p[2] > 1.592 - max(0, .07 - p[0]) * .55, .013, wool, .0015, 5, 1, 'cap', tile=.16, thick=.004, fold=(22, 22, 50))
    garment(lambda p, k: k == 'head' and 1.42 < p[2] < 1.600 and p[0] < (.052 if woman else .030), .008 if woman else .004, hair(), .002, 2, 1, 'locks', tile=.05, thick=.003, fold=(60, 60, 12))
    garment(lambda p, k: k == 'head' and p[2] < 1.470, .022, scarf, .005, 10, 1, 'scarf', fold=(14, 14, 40))
    H = tree([p for p in parts if p.name.startswith(('face', 'locks'))])
    def band(z, lift, r, mat, wide): q = [on(H, (.02 + .16 * cos(a), .14 * sin(a), z(cos(a))), lift)[0] * 100 for a in [pi + i * 2 * pi / 26 for i in range(26)]]; q = [(q[i - 1] + q[i] * 2 + q[(i + 1) % 26]) / 4 for i in range(26)]; pipe(q + q[:2], r, mat, 8, (.3, 12), flat_=wide)
    band(lambda c: 1.598 - max(0, .45 - c) * .030, .008, 1.25, wool, 1.9); band(lambda c: 1.462 + .004 * c, .016, 1.5, scarf, 1.5)
    if woman: # a plait over her shoulder
        W = tree([p for p in parts if p.name.startswith(('jacket', 'scarf', 'locks'))]); q = [on(W, p, .012) for p in ((-.03, .085, 1.53), (.02, .11, 1.47), (.08, .12, 1.42), (.14, .11, 1.36), (.18, .10, 1.29), (.2, .095, 1.22), (.2, .09, 1.15))]; line = path(*[c * 100 for c, _ in q], n=6); m = len(line)
        def lock(k, i): t = i / (m - 1); n = q[min(6, round(t * 6))][1]; d = (line[min(i + 1, m - 1)] - line[max(i - 1, 0)]).normalized(); s = n.cross(d); w = 2 * pi * (t * 7 + k / 3); return line[i] + (s * 1.25 * cos(w) + n * .55 * sin(2 * w)) * (1 - .4 * t)
        for k in range(3): pipe([lock(k, i) for i in range(m)], lambda t: 1.15 * (1 - .4 * t), hair(), 6, (.1, 6))
    else: # the bad leg: two straight sticks bound to it
        L = lambda j, k: (Vector(B[j][0]) * (1 - k) + Vector(B[j][1]) * k) * 100
        for s in (1, -1): a, b = L('upperleg02.R', .35), L('lowerleg02.R', .85); pipe([a + Vector((1, s * 10.5, 0)), (a + b) / 2 + Vector((0, s * 8.8, 0)), b + Vector((0, s * 7.5, 0))], 1.5, logwood(), 7, (1, 40))
        K = tree([tr])
        for z in (.62, .50, .36, .23): c = min((L(j, k / 8) for j in ('upperleg02.R', 'lowerleg01.R', 'lowerleg02.R') for k in range(9)), key=lambda p: abs(p.z - z * 100)); q = [on(K, (c.x / 100 + .14 * cos(a), c.y / 100 + .10 * sin(a), z), .006 + .022 * abs(sin(a)) ** 3)[0] * 100 for a in [i * 2 * pi / 18 for i in range(18)]]; pipe(q + q[:1], .7, scarf, 6, (.2, 10), flat_=3)
    garment(lambda p, k: k == 'hand' or (k == 'arm' and p[2] < 1.115 and abs(p[1]) > .37), .0045, glove, .0008, 1, 0, 'gloves', tile=.12, thick=0, fold=(40, 40, 40))
    for s in 'LR': q, r = Vector(B['lowerarm02.' + s][1]), Vector(B['lowerarm02.' + s][0]); d = (q - r).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); c = q - d * .028; pipe([M(c + (u * cos(a) + w * sin(a)) * .043) for a in [i * 2 * pi / 18 for i in range(19)]], 1.5, scarf, 6, (.2, 10))
    garment(lambda p, k: k == 'foot' or (k == 'leg' and p[2] < .27), .012, glove, .002, 7, 0, 'boots', tile=.16, thick=0, fold=(20, 20, 30), voxel=.012)
    mine = parts[before:]; del parts[before:]; rest = list(parts); parts[:] = mine; o = film.part('Person' + name, sharp=60); film.made.clear(); parts[:] = rest
    return o

class Puppet:
    def __init__(p, o, place, turn, size):
        keep, film.POSES = film.POSES, {}
        try: film.POSES = {'Stand': []}; p.arm = skeleton(o)
        finally: film.POSES = keep
        film.made.clear(); p.o = o; p.arm.animation_data_clear(); p.to = Matrix.Translation(Vector(place) / 100) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Diagonal((*size, 1)); p.back = p.to.inverted()
    def head(p, b): return p.arm.pose.bones[b].head.copy()
    def turn(p, b, R): # about the bone's own joint
        q = p.arm.pose.bones[b]; h = q.head.copy(); q.matrix = Matrix.Translation(h) @ R.to_4x4() @ Matrix.Translation(-h) @ q.matrix; bpy.context.view_layer.update()
    def lean(p, b, x=0, y=0, z=0): p.turn(b, Matrix.Rotation(math.radians(z), 3, 'Z') @ Matrix.Rotation(math.radians(y), 3, 'Y') @ Matrix.Rotation(math.radians(x), 3, 'X'))
    def aim(p, b, end, at): # end: the joint that shall lie towards the place
        h = p.head(b); p.turn(b, (p.head(end) - h).rotation_difference(at - h).to_matrix())
    def reach(p, a, b, c, to, side, own=False): # two bones: a and b, whose far joint c comes to a place in the boat; side: where the elbow or knee points
        to = Vector(to) if own else p.back @ (Vector(to) / 100); h = p.head(a); l1, l2 = (p.head(b) - h).length, (p.head(c) - p.head(b)).length; d = to - h; r = min(d.length, (l1 + l2) * .995); d.normalize()
        k = (l1 * l1 - l2 * l2 + r * r) / 2 / r; s = Vector(side); s = (s - d * s.dot(d)).normalized(); p.aim(a, b, h + d * k + s * math.sqrt(max(0, l1 * l1 - k * k))); p.aim(b, c, h + d * r)
    def hand(p, s, way, palm, curl): # fingers towards way, palm towards palm (in the body's own directions), fingers closed by curl degrees a joint
        w = 'wrist.' + s; f = lambda: (p.head('finger3-1.' + s) - p.head(w)).normalized(); p.aim(w, 'finger3-1.' + s, p.head(w) + Vector(way))
        a = p.head('finger2-1.' + s) - p.head('finger5-1.' + s); n = f().cross(a).normalized() * (1 if s == 'R' else -1); n = n if True else n; want = Vector(palm); want = (want - f() * want.dot(f())).normalized(); p.turn(w, n.rotation_difference(want).to_matrix())
        a = f().cross(want).normalized()
        for i in range(2, 6):
            for j in range(1, 4): p.turn(f'finger{i}-{j}.{s}', Matrix.Rotation(math.radians(curl), 3, a))
        if curl > 20: p.turn('finger1-2.' + s, Matrix.Rotation(math.radians(curl * .6), 3, a))
    def done(p, budget):
        o = p.o; bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.modifier_apply(modifier='Bones'); o.parent = None; o.data.transform(p.to); bpy.data.objects.remove(p.arm); o.vertex_groups.clear()
        n = sum(len(q.vertices) - 2 for q in o.data.polygons); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = budget / n; bpy.ops.object.modifier_apply(modifier='d'); o.data.set_sharp_from_angle(angle=math.radians(60)); print('WW person', n, '->', sum(len(q.vertices) - 2 for q in o.data.polygons)); parts.append(o)

@piece('Friends')
def f():
    rowboat()
    for o in parts: # the right oar lies closer to the side: there is a leg to make room for
        x, y = [[v.co[i] for v in o.data.vertices] for i in (0, 1)]
        if len(x) < 400 and min(x) > -1.6 and max(x) < 1.35 and max(x) - min(x) > .5 and -.36 < min(y) and max(y) < -.13 and max(y) - min(y) < .17: o.data.transform(Matrix.Translation((0, -.13, 0))); print('WW oar')
    HIP = .93 # the joint of the hip when standing; seated it is 9 cm over the bench
    # Rauf, aft, beside the motor's handle: his left hand on it, the bound right leg straight out
    p = Puppet(dress(BLUE_, 'Blue', False), (-160, -25, 21 + 9 - 93), 0, (1, 1, 1)); p.lean('spine05', y=4); p.lean('spine03', y=7, z=-4); p.lean('spine01', y=5); p.lean('head', y=-15, z=-2)
    p.reach('upperleg01.L', 'lowerleg01.L', 'foot.L', (-112, -8, 15), (.6, .1, 1)); p.reach('upperleg01.R', 'lowerleg01.R', 'foot.R', (-76, -19, 19), (0, 0, 1)); p.aim('foot.L', 'foot.L', p.head('foot.L')); p.lean('foot.R', y=-8)
    p.reach('upperarm01.L', 'lowerarm01.L', 'wrist.L', (-166, -4, 68), (-.8, .45, -.7)); p.hand('L', (.15, .8, -.4), (0, -.4, -1), 48)
    p.reach('upperarm01.R', 'lowerarm01.R', 'wrist.R', (-126, -31, 44), (-.4, -1, -.2)); p.hand('R', (.9, .15, -.35), (0, 0, -1), 14); p.done(BUDGET)
    # Nigar, forward, half turned to the shore ahead, waving
    p = Puppet(dress(ORANGE_, 'Orange', True), (84, 0, 25 + 8 - 93 * .95), 0, (.95, .90, .95)); p.lean('spine05', y=2); p.lean('spine03', y=3, x=-4); p.lean('head', y=-15, z=0)
    p.reach('upperleg01.L', 'lowerleg01.L', 'foot.L', (128, 14, 15), (.5, .35, 1)); p.reach('upperleg01.R', 'lowerleg01.R', 'foot.R', (121, -13, 15), (.5, -.35, 1))
    p.lean('clavicle.R', x=14); h = p.head('upperarm01.R'); p.reach('upperarm01.R', 'lowerarm01.R', 'wrist.R', h + Vector((.16, -.20, .43)), (0, -1, -.35), True); p.hand('R', (.05, -.16, 1), (1, 0, 0), 5)
    p.reach('upperarm01.L', 'lowerarm01.L', 'wrist.L', (108, 20, 52), (-.5, 1, -.2)); p.hand('L', (.8, -.25, -.4), (0, 0, -1), 16); p.done(BUDGET)

if __name__ == '__main__': run(('Friends',))
