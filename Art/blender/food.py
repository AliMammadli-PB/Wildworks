"""Food for the road: strips of meat dried with salt, a trout from the fire.
  blender -b -P Art/blender/food.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb and Icon_<Name>.png, as found.py does.
One baked surface each (goods.py); same places and sizes as the models they replace. The trout is that of life.py under a new skin. All shapes and surfaces are ours."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from goods import *
import life
TROUT = life.pieces['FishRoast']
pieces.clear()

def laid(tone): # cord of three strands: the groove runs round it
    def make(g):
        u = g.new('UVMap', uv_map='UVMap'); q = g.new('SeparateXYZ'); g.put(q.inputs[0], u.outputs[0]); s = g.do('ABSOLUTE', g.do('SINE', g.mul(g.add(g.mul(q.outputs[0], 3.), g.mul(q.outputs[1], 9.)), pi))); a, f = g.fog(2.5, 6), g.fog(.16, 5); c = g.mix(a, tuple(v * .7 for v in tone), tone); c = g.mix(g.mul(g.ramp(f, .5, .75), .4), c, tuple(min(1, v * 1.5) for v in tone)); c = g.mix(g.ramp(s, .5, .0, 0, .8), c, tuple(v * .22 for v in tone)); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(.7), .2, .9)), .6), c, (.05, .03, .018)); return c, .86, 0., g.add(g.mul(s, .09), g.mul(f, .03))
    return stuff('cord', make, 0)
def jerky_(g): # hard and dark, red where it is thin, drawn into folds along the grain; salt in the folds
    t, e, seed = g.attr('strip'); x, y, z = g.xyz; a = g.fog(3.2, 7, .66, .4); fold = g.fog(.75, 6, .62, .8, 3., (5, 1, 1)); fine = g.fog(.22, 5, .66, .3, stretch=(6, 1, 1)); thin_ = g.add(g.ramp(e, .55, 1., 0, .5), g.mul(g.sub(a, .4), .9)); c = g.mix(thin_, (.022, .0075, .0055), (.105, .021, .011)); c = g.mix(g.mul(g.ramp(fold, .52, .72), .5), c, (.135, .038, .020)); c = g.mix(g.mul(g.ramp(fold, .44, .32), .75), c, (.014, .005, .004))
    fat = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(g.fog(1.5, 5, .6, .7, 9., (5, 1, 1)), .5)), .035, .012), g.ramp(g.fog(3.5, 3, off=5.), .53, .64)); c = g.mix(g.mul(fat, .75), c, (.42, .23, .10)); grain = g.cells(.17); salt = g.mul(g.ramp(grain, .40, .24), g.ramp(g.fog(1.7, 6, .74, off=21.), .55, .68)); frost = g.mul(g.ramp(g.fog(2.6, 7, .72, off=27.), .50, .72), g.ramp(fold, .60, .42), .35); c = g.mix(frost, c, (.42, .34, .30)); c = g.mix(g.mul(salt, .85), c, (.74, .71, .68))
    return c, g.mix(g.top(salt, frost), g.ramp(a, .3, .7, .30, .52), .72), 0., g.add(g.mul(fold, .42), g.add(g.mul(fine, .08), g.add(g.mul(a, .20), g.mul(salt, .06))))
@good('DriedMeat')
def f():
    m = stuff('jerky', jerky_, .05); nu, nv = 9, 30
    for i in range(8):
        q, w, L = rnd(0, 99), rnd(4.4, 6.3), rnd(22, 28.5); row = i % 3 if i < 6 else (.55, 1.5)[i - 6]; y0 = -4.9 + 5. * row + rnd(-.5, .5); z0 = .75 + (0, 1.75, 3.45)[i // 3] + (.3 if row == 1 else 0); a, V, A = rnd(-.10, .10), [], []; h = rnd(.34, .56); x0 = rnd(-1, 1)
        def mid(u, v): # a strip pulled off along the grain: ragged sides, one end torn to a point, curled as it dried
            e = w * (.24 + .76 * sin(pi * (.05 + .90 * v)) ** .65) * (1 + .40 * n2(v * 3.5, q) + .30 * n2(v * 10, q + 5 * round(u))); x = x0 + (v - .5) * L * (1 - .05 * abs(2 * u - 1) + .05 * n2(u * 4, q)); y = (u - .5) * e + 1.0 * n2(v * 2.2, q + 9); return Vector((x, y0 + y + x * a, z0 + .75 * n2(v * 3.2, q, u * 1.2) + .30 * n2(v * 9, q, u * 3) + (abs(x) / 14) ** 3 * 1.5 * n2(q, 3) + .75 * (2 * u - 1) ** 2 * (.5 + n2(v * 2.4, q + 20))))
        for s in (1, -1):
            for j in range(nv + 1):
                for k in range(nu + 1): u, v = k / nu, j / nv; e = max(abs(2 * u - 1), abs(2 * v - 1) ** 6); p = mid(u, v); V.append(p + Vector((0, 0, s * h * (1 - e ** 4) ** .5 * (1 + .5 * n2(v * 6, u * 3, q))))); A.append((v, e, q))
        n = (nu + 1) * (nv + 1); I = lambda j, k, s: s * n + j * (nu + 1) + k; F = [(I(j, k, 0), I(j + 1, k, 0), I(j + 1, k + 1, 0), I(j, k + 1, 0)) for j in range(nv) for k in range(nu)]; F += [tuple(c + n for c in q_[::-1]) for q_ in F]; o = quads(V, F, m, True, 2.); tag(o, 'strip', A)
    cord = laid((.36, .255, .145))
    for x in (-5.6, 5.4): pipe([(x + .4 * sin(a * 2), 8.3 * abs(cos(a)) ** .62 * (1 if cos(a) > 0 else -1), 2.95 + 2.95 * abs(sin(a)) ** .72 * (1 if sin(a) > 0 else -.93)) for a in [2 * pi * i / 34 for i in range(35)]], .30, cord, 7, (1, 3))
    for s in (-1, 1): pipe(path((5.4, 0, 5.95), (6.3, s * 1.9, 6.7), (7.4, s * 4.2, 6.2), (8.9, s * 5.6, 5.2), n=5), .27, cord, 7, (1, 3))
    lump(lambda d: Vector((5.45 + d.x * .62, d.y * .72, 6.05 + d.z * .48)), cord, (12, 8))

def roasted(g): # skin gone gold and brown, black where the flame got at it, cut across three times so that it cooks: white flakes in the cuts
    x, y, z = g.xyz; fin, wood, s_ = g.attr('part'); a, f, b = g.fog(2.6, 7, .66), g.fog(.28, 5, .66), g.fog(.8, 6, .7, off=6.); scale_ = g.cells(.30, stretch=(1.2, 1, 1)); mid = g.add(y, g.mul(g.mul(x, x), -.0105)); side = g.do('ABSOLUTE', mid)
    c = g.mix(a, (.17, .058, .014), (.46, .215, .052)); c = g.mix(g.mul(g.ramp(b, .5, .75), .5), c, (.62, .40, .16)); c = g.mix(g.mul(g.ramp(scale_, .3, .55), .25), c, (.13, .05, .015)); cut = 0.
    for x0 in (6.0, 1.4, -3.2): cut = g.top(cut, g.mul(g.ramp(g.do('ABSOLUTE', g.add(g.sub(x, x0), g.add(g.mul(mid, .55), g.mul(g.sub(b, .5), .5)))), .40, .12), g.ramp(side, 2.4, 1.3)))
    lip = 0.
    for x0 in (6.0, 1.4, -3.2): lip = g.top(lip, g.mul(g.ramp(g.do('ABSOLUTE', g.add(g.sub(x, x0), g.add(g.mul(mid, .55), g.mul(g.sub(b, .5), .5)))), .95, .50), g.ramp(side, 2.7, 2.0)))
    burn = g.ramp(g.add(g.mul(g.fog(2.1, 8, .74, .5, 12.), .8), g.add(g.mul(g.ramp(side, 1.2, 3.2), .17), g.add(g.mul(lip, .08), g.mul(g.ramp(x, 9., 15.), .10)))), .41, .55); c = g.mix(g.mul(burn, .92), c, g.mix(f, (.012, .006, .004), (.060, .024, .010))); gill = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(g.add(x, g.mul(g.mul(mid, mid), .28)), 10.6)), .17, .05), g.ramp(side, 2.3, 1.9)); c = g.mix(g.mul(gill, .9), c, (.015, .007, .004)); flake = g.fog(.30, 4, .6, .6, 5., (.6, 2.5, 1)); c = g.mix(cut, c, g.mix(flake, (.20, .085, .030), (.50, .335, .185))); c = g.mix(g.mul(fin, .85), c, g.mix(f, (.016, .008, .005), (.17, .070, .022)))
    c = g.mix(s_, c, g.mix(b, (.34, .29, .21), (.60, .55, .45))); w = g.mix(g.ramp(g.add(x, g.mul(g.fog(3, 5), 5.)), 23., 17.), g.mix(g.fog(1.2, 6, .6, stretch=(9, 1, 1)), (.27, .17, .085), (.47, .33, .19)), (.020, .012, .008)); c = g.mix(wood, c, w); wet = g.ramp(a, .3, .7, .20, .40); r = g.mix(burn, wet, .55); r = g.mix(cut, r, .38); return c, g.mix(g.top(wood, fin), r, .75), 0., g.mix(wood, g.add(g.mul(f, .05), g.add(g.mul(b, .24), g.add(g.mul(g.top(cut, gill), -.30), g.add(g.mul(g.sub(lip, cut), .08), g.mul(cut, flake, .12))))), g.mul(f, .03))
@good('FishRoast')
def f():
    TROUT(); import bmesh; o = parts[0]
    if o.data.color_attributes: [o.data.color_attributes.remove(c) for c in list(o.data.color_attributes)]
    o.data.materials.clear(); o.data.materials.append(stuff('roasted', roasted, .04)); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons)); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); b.verts.ensure_lookup_table(); part, seen = [(0, 0, 0)] * len(b.verts), set()
    for v in b.verts:
        if v.index in seen: continue
        isle, todo = [], [v]; seen.add(v.index)
        while todo:
            q = todo.pop(); isle.append(q)
            for e in q.link_edges:
                n = e.other_vert(q)
                if n.index not in seen: seen.add(n.index); todo.append(n)
        lo, hi = min(q.co.x for q in isle) * 100, max(q.co.x for q in isle) * 100; kind = (0, 1, 0) if hi > 30 or lo < -20 else (0, 0, 0) if len(isle) > 200 else (0, 0, 1) if lo > 11.5 else (1, 0, 0)
        for q in isle: part[q.index] = kind
    # the fins are whole sheets, made to be cut by a picture: here they are burnt back between their rays
    b.to_mesh(o.data); b.free(); tag(o, 'part', part); b = bmesh.new(); b.from_mesh(o.data); l = b.verts.layers.float_vector['part']; fin = lambda v: v[l].x > .5; skin = [v.co.copy() for v in b.verts if max(v[l]) < .5]
    bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if all(map(fin, e.verts))], cuts=3, use_grid_fill=True)
    for v in b.verts:
        if not fin(v): continue
        foot = min(skin, key=lambda q: (q - v.co).length_squared); d = v.co - foot; n = math.atan2(d.y, d.x + 1e-6); v.co = foot + d * (1 - min(.75, .30 * min(1, d.length / .02) + .85 * abs(noise.noise(Vector((n * 9, foot.x * 400, foot.y * 90)))) * min(1, d.length / .016))) + Vector((0, 0, .0016 * noise.noise(v.co * 130)))
    b.to_mesh(o.data); b.free()

if __name__ == '__main__': run()
