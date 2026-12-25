"""Does the oil well's linkage turn freely? Takes its crank round in steps of 15 degrees, solves where arms and beam must stand, and lists what each moving part comes closer to than 1 cm, with the joints left out.
  blender -b -P Art/blender/crankturn.py          no file written. The same formulas move it in the game: see pose()"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.argv = sys.argv[:1] + ['--', 'none']
from bigmake import *
from mathutils.bvhtree import BVHTree
C, R_, L, O, T = (-84., 116.), 32., 348., (0., 504.), (-116., -40.)   # crank, its pin's radius, the arms, the beam's pivot, the tail's bearing seen from there
def pose(t): # t: the crank's angle, 0 as drawn (pin towards -X), turning so that the pin goes up first. Gives the beam's tilt (tail down is above nought), the arms' lean, how far the rod has gone up
    pin = (C[0] - R_ * cos(t), C[1] + R_ * sin(t)); a, b = -.6, .6
    def miss(k): x, z = T[0] * cos(k) - T[1] * sin(k), T[0] * sin(k) + T[1] * cos(k); return math.hypot(O[0] + x - pin[0], O[1] + z - pin[1]) - L
    for _ in range(60): # the tail sinks as k grows
        m = (a + b) / 2
        if (miss(a) > 0) == (miss(m) > 0): a = m
        else: b = m
    k = (a + b) / 2; x, z = O[0] + T[0] * cos(k) - T[1] * sin(k), O[1] + T[0] * sin(k) + T[1] * cos(k); return k, math.atan2(x - pin[0], z - pin[1]), k * 115.4
def turned(V, at, k): c, s = cos(k), sin(k); return [Vector((at[0] + (v.x - at[0]) * c - (v.z - at[1]) * s, v.y, at[1] + (v.x - at[0]) * s + (v.z - at[1]) * c)) for v in V]
if __name__ == '__main__':
    parts.clear(); bigworks.GROUPS.clear(); works.random.seed(sum(map(ord, 'OilRigBig'))); bigworks.pieces['OilRigBig'][0](); bpy.context.view_layer.update(); ids = {bigworks.GROUPS[g][0]: g for g in ('Crank', 'Arms', 'Beam', 'Rod')}; S_ = {}
    for i, o in enumerate(parts):
        a = o.data.attributes.get('body'); g = ids.get(a.data[0].value if a and len(a.data) else 0, 'Body'); S_.setdefault(g, []).append(([o.matrix_world @ v.co * 100 for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons], o.data.materials[0].name))
    print({g: len(v) for g, v in S_.items()}); still = [(BVHTree.FromPolygons(V, F), n, V) for V, F, n in S_['Body']]; seen = {}; tilt = []
    for d in range(0, 360, 15):
        t = d * pi / 180; k, lean, up = pose(t); tilt.append((round(k * 180 / pi, 1), round(up, 1))); now = {}
        for g, P in S_.items():
            if g == 'Body': continue
            for V, F, n in P:
                if g == 'Crank': W = turned(V, C, -t)
                elif g == 'Beam': W = turned(V, O, k)
                elif g == 'Arms': W = turned(V, (-116, 464), -lean); x, z = O[0] + T[0] * cos(k) - T[1] * sin(k), O[1] + T[0] * sin(k) + T[1] * cos(k); W = [v + Vector((x + 116, 0, z - 464)) for v in W]
                else: W = [v + Vector((0, 0, up)) for v in V]
                now.setdefault(g, []).append((BVHTree.FromPolygons(W, F), n, W))
        def test(a, A, b, B):
            for i, (t1, n1, W) in enumerate(A):
                for j, (t2, n2, V) in enumerate(B):
                    if t1.overlap(t2): c = sum(W, Vector()) / len(W); seen.setdefault((a, i, n1, b, j, n2), []).append((d, tuple(round(q) for q in c)))
        for g in now: test(g, now[g], 'Body', still)
        for a, b in (('Crank', 'Arms'), ('Crank', 'Beam'), ('Crank', 'Rod'), ('Arms', 'Beam'), ('Beam', 'Rod')): test(a, now[a], b, now[b])
    print('TILT', tilt)
    for k, v in sorted(seen.items()): print('TOUCH', k[0], k[2], '<->', k[3], k[5], 'steps', [q[0] for q in v][:24] if len(v) < 24 else 'all', 'at', v[0][1])
