"""What is gathered and what stands at the camp, where the first models still looked like toys: a fresh trout, a bundle of bast, a coil of rope, a sprig of
berries, the slab of the trap, the bed's linen, the coat's hide, the water in the bucket, the case of the model.
  blender -b -P Art/blender/gathered.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb and Icon_<Name>.png, as found.py does.
What was good is kept: was() takes a model as it stood at BEFORE and gives its parts by material; only the weak ones are made anew, and those are baked onto one surface (goods.py)."""
import sys, subprocess, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ores import *
from food import along, flesh_body, SLITS
import goods
from mathutils.bvhtree import BVHTree
pieces.clear()
N3 = noise.noise
BEFORE = 'fa47ee3'
HERE = Path(__file__).resolve().parents[2]

def was(name): # {material: body} of the model as it was
    ask = subprocess.run(['git', 'show', f'{BEFORE}:Art/genesis/found/GX_{name}.glb'], cwd=HERE, capture_output=True, check=True).stdout
    if ask[:4] != b'glTF': ask = subprocess.run(['git', 'lfs', 'smudge'], cwd=HERE, input=ask, capture_output=True, check=True).stdout
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'was.glb'; p.write_bytes(ask); old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(p)); new = [o for o in bpy.data.objects if o not in old]
    got = {}; bodies = [o for o in new if o.type == 'MESH']
    for o in bodies:
        o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix(); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        for u in o.data.uv_layers: u.name = 'UVMap'
        if len(o.data.materials) > 1:
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='MATERIAL'); bpy.ops.object.mode_set(mode='OBJECT')
        for q in bpy.context.selected_objects: m = q.data.materials[q.data.polygons[0].material_index if len(q.data.materials) > 1 else 0]; q.data.materials.clear(); q.data.materials.append(m); q.data.polygons.foreach_set('material_index', [0] * len(q.data.polygons)); got[m.name] = q
    [bpy.data.objects.remove(o) for o in new if o.type != 'MESH']; return got
def pull(got, word): return got.pop(next(k for k in got if word in k)) # the part whose material has this word in its name
def with_(name, size, keep, **kw): # bakes what lies in parts, then the kept parts lie down beside it
    goods.bake(name, size, **kw); parts.extend(keep)
def islands(o): # the points of each loose piece, in centimetres
    me = o.data; up = list(range(len(me.vertices)))
    def top(i):
        while up[i] != i: up[i] = up[up[i]]; i = up[i]
        return i
    at = {}
    for v in me.vertices: k = tuple(round(c * 2e4) for c in v.co); up[v.index] = at.setdefault(k, v.index)
    for e in me.edges: a, b = (top(i) for i in e.vertices); up[a] = b
    out = {}; [out.setdefault(top(v.index), []).append(v.co * 100) for v in me.vertices]; return list(out.values())
def crease(p, k=6.): return (1 - min(1, abs(N3(p)) * 2.2)) ** k # 1 on a thin crooked line

# ---- a brown trout, fresh from the water, upright; nose to +X. It also swims: the red of its point colours says how far a point swings
def fresh(g):
    kind, u, v = g.attr('trout'); x, y, z = g.xyz; a, b, f = g.fog(3.4, 7, .62), g.fog(.9, 7, .68, off=5.), g.fog(.22, 5, .66); scale_ = g.cells(.105, stretch=(1.7, 1, 1)); high = g.add(z, g.mul(g.sub(a, .5), 1.3))
    c = g.mix(g.ramp(high, -2.4, -.9), (.60, .54, .41), g.mix(b, (.27, .185, .065), (.40, .29, .115))); c = g.mix(g.ramp(high, -.5, 1.5), c, g.mix(b, (.095, .078, .030), (.175, .135, .050))); c = g.mix(g.ramp(high, 1.2, 2.7), c, g.mix(b, (.030, .029, .015), (.072, .060, .027)))
    head = g.ramp(x, 9.6, 11.2); c = g.mix(g.mul(head, g.ramp(high, -1.4, .4), .55), c, (.060, .049, .022)); c = g.mix(g.mul(head, g.ramp(g.fog(1.4, 5, off=8.), .5, .62), .14), c, (.36, .26, .10))
    def dots(size, r, off, lot, far_y=.22, ring=.17): # some of the cells carry a spot, each of its own size
        d = g.new('TexVoronoi'); w = g.scaled((1 / size, 1 / size * far_y, 1 / size * 1.08), (off, off * .6, off * .2)); n = g.new('TexNoise'); g.put(n.inputs['Vector'], g.scaled(1 / size * 1.4)); n.inputs['Scale'].default_value = 1; s = g.new('VectorMath', operation='MULTIPLY_ADD'); g.put(s.inputs[0], n.outputs[1]); s.inputs[1].default_value = (.34,) * 3; g.put(s.inputs[2], w); g.put(d.inputs['Vector'], s.outputs[0]); d.inputs['Scale'].default_value = 1; q = g.new('SeparateColor'); g.put(q.inputs[0], d.outputs['Color'])
        r_ = g.mul(r, g.ramp(q.outputs[1], 0, 1, .55, 1.15)); far = d.outputs['Distance']; on = g.ramp(q.outputs[0], lot, lot + .01); return g.mul(on, g.ramp(g.sub(far, r_), .035, -.045)), g.mul(on, g.ramp(g.sub(far, r_), ring, .03), g.ramp(q.outputs[2], .45, .50))
    side = g.mul(g.ramp(high, -1.7, -.6), g.ramp(kind, .4, .1)); s1, h1 = dots(.80, .19, 0., .22); s2, h2 = dots(1.15, .13, 37., .30); low = g.mul(g.ramp(high, 1.0, .3), g.ramp(x, 9., 7.5)); s3, h3 = dots(.60, .27, 71., .08, 1., .11); back = g.mul(g.ramp(high, .1, 1.1), g.ramp(kind, .4, .1)); c = g.mix(g.mul(h3, back, .42), c, (.23, .185, .095)); c = g.mix(g.mul(s3, back, .92), c, (.009, .008, .006)); c = g.mix(g.mul(h1, side, g.ramp(high, 2.4, 1.0), .36), c, (.42, .34, .19)); c = g.mix(g.mul(s1, side, .93), c, g.mix(f, (.010, .008, .006), (.030, .020, .012))); c = g.mix(g.mul(h2, side, low, .55), c, (.46, .38, .25)); c = g.mix(g.mul(s2, side, low, .9), c, (.34, .045, .016))
    line = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(z, g.add(.28, g.mul(x, .012)))), .11, .02), g.ramp(x, 9.4, 8.6), g.ramp(kind, .4, .1)); c = g.mix(g.mul(line, .42), c, (.050, .038, .018)); shell = g.mul(g.ramp(scale_, .28, .55), g.ramp(x, 10.4, 9.2)); c = g.mix(g.mul(shell, .16), c, g.hue(c, 1., .55)); silver = g.mul(g.ramp(b, .38, .70), g.ramp(high, 1.2, -.4)); c = g.mix(g.mul(silver, .30), c, (.66, .60, .46))
    c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(.7), .25, .85)), .6, g.ramp(x, -13.6, -11., .12, 1.), g.ramp(kind, .9, .5)), c, (.050, .022, .012))
    c = g.mix(g.mul(g.ramp(u, .15, .9), g.ramp(kind, .4, .1), .88), c, (.028, .012, .009)) # the dark in the gill gap and between the lips
    fin, eye = g.ramp(kind, .5, .9), g.mul(g.ramp(v, .18, .215), g.ramp(kind, .4, .1)); u_ = g.add(u, g.mul(g.sub(g.fog(1.3, 4, off=6.), .5), .7)); apart = g.sub(.5, g.do('PINGPONG', u_, .5)); ray = g.ramp(g.do('ABSOLUTE', g.sub(apart, g.ramp(v, .22, 1.05, 0., .27))), g.ramp(v, 0., 1., .15, .085), g.ramp(v, 0., 1., .03, .01)); web = g.mix(g.ramp(v, .1, 1.), (.085, .062, .032), (.270, .228, .150)); web = g.mix(g.mul(g.ramp(z, -.5, -2.2), g.ramp(v, 1.05, .45, .30, .75)), web, (.225, .158, .080)); web = g.mix(g.mul(ray, g.ramp(v, .2, 1., .34, .24)), web, (.070, .048, .024)); web = g.mix(g.mul(g.ramp(z, .5, 2.4), g.ramp(g.cells(.62, warp=.4), .30, .20), .85), web, (.016, .012, .008)); c = g.mix(fin, c, web)
    iris = g.mix(g.fog(.10, 4), (.085, .052, .019), (.250, .155, .050)); iris = g.mix(g.mul(g.ramp(g.fog(.055, 5, .7, off=9.), .50, .62), .75), iris, (.022, .015, .009)); iris = g.mix(g.ramp(v, .355, .218), iris, (.012, .010, .008)); iris = g.mix(g.mul(g.ramp(v, .541, .573), .7), iris, (.42, .29, .10)); iris = g.mix(g.ramp(v, .577, .605), iris, (.004, .004, .005)); c = g.mix(eye, c, iris)
    r = g.add(g.ramp(b, .3, .7, .22, .40), g.mul(shell, .10)); r = g.mix(fin, r, .42); r = g.mix(eye, r, .06); return c, r, 0., g.mul(g.sub(1, eye), g.add(g.mul(shell, -.0035), g.add(g.mul(f, .003), g.mul(fin, ray, .0045))))
def level(o): # a fin is thinner than what its light body can round: each side takes the way its skin looks, right out to the edge, and no baked relief over it, or its rim turns black
    from PIL import Image, ImageDraw
    me = o.data; kind = np.array([a.vector[0] for a in me.attributes['trout'].data]); own_ = [n.vector.copy() for n in me.corner_normals]; uv = me.uv_layers[0].data; root = list(range(len(me.vertices)))
    def top(i):
        while root[i] != i: root[i] = root[root[i]]; i = root[i]
        return i
    for e in me.edges: root[top(e.vertices[0])] = top(e.vertices[1])
    fins = {}; [fins.setdefault(top(p.vertices[0]), []).append(p) for p in me.polygons if min(kind[v] for v in p.vertices) > .8]; t = next(n for n in me.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image.name.endswith('_Normal')).image; S = t.size[0]; im = Image.new('L', (S, S)); d = ImageDraw.Draw(im); print('WW fins', len(fins), flush=True)
    for F in fins.values():
        A = sum(np.outer(p.normal, p.normal) * p.area for p in F); N_ = Vector(np.linalg.eigh(A)[1][:, -1]); at = {}
        for p in F:
            k = p.normal.dot(N_)
            if abs(k) > .6:
                for v in p.vertices: at[v] = at.get(v, Vector()) + p.normal * math.copysign(p.area, k)
        for p in F:
            k = 1 if p.normal.dot(N_) >= 0 else -1; d.polygon([tuple(uv[l].uv * S) for l in p.loop_indices], fill=255); d.line([tuple(uv[l].uv * S) for l in (*p.loop_indices, p.loop_indices[0])], fill=255, width=5)
            for l, v in zip(p.loop_indices, p.vertices): own_[l] = ((at.get(v, N_).normalized() * .8 + N_ * .2) * k).normalized()
    me.normals_split_custom_set(own_); px = np.empty(S * S * 4, 'f'); t.pixels.foreach_get(px); px = px.reshape(S, S, 4); px[np.asarray(im) > 0] = (.5, .5, 1, 1); t.pixels.foreach_set(px.ravel()); t.update(); t.pack()
@piece('Fish')
def f():
    m = stuff('fresh', fresh, 0); nx, n = 340, 132; V, A = [], []; EYE = (13.25, .62) # its ball is 1.3 cm across
    HEAD = [(8., 2.80, 1.82), (10.4, 2.44, 1.64), (12.2, 2.02, 1.42), (13.8, 1.60, 1.19), (15.0, 1.25, 1.00), (16.1, .95, .82)] # blunt, as a trout's is; the roasted one keeps food.BODY
    def girth(x, i):
        if x < 8.: return along(x, i)
        a, b = next(q for q in zip(HEAD, HEAD[1:]) if x <= q[1][0] + 1e-6); t = (x - a[0]) / (b[0] - a[0]); return a[i] * (1 - t) + b[i] * t
    for i in range(nx + 1):
        x = -13.0 + 29.1 * (i / nx); q = min(x, 16.1); H, Z = girth(q, 1) * (1 + .15 * math.exp(-((x - 3) / 7.) ** 2)), girth(q, 2) * 1.04; nose = min(1, max(0, (x - 14.75) / 1.35)); round_ = math.sqrt(max(.0, 1 - nose ** 2.6)); H *= round_; Z *= round_; root = max(0, -11.2 - x) / 1.8; Z *= 1 - .86 * root ** 1.5; H *= 1 - .10 * root ** 2 # the body runs out into the tail
        for j in range(n):
            t = 2 * pi * j / n; c_, s_ = cos(t), sin(t); z = H * math.copysign(abs(c_) ** .95, c_) * (.96 if c_ > 0 else 1.); y = Z * math.copysign(abs(s_) ** .90, s_); d = 0.; flank = abs(s_) ** .5; p = Vector((x, y, z))
            g_ = x - (10.1 - .17 * (z + .1) ** 2); ins = max(0, 1 - ((z + .15) / 2.1) ** 4) * flank; lift_ = lambda g, k: 1 / (1 + math.exp(-max(-50, min(50, g * k)))); d += .20 * ins * lift_(g_, 9) * math.exp(-max(0, g_) / 1.5) - .20 * ins * math.exp(-((g_ + .16) / .14) ** 2); g2 = x - (11.62 - .15 * (z + .15) ** 2 + .16 * z); d += .085 * ins * lift_(g2, 9) * math.exp(-max(0, g2) / .8) - .055 * ins * math.exp(-((g2 + .12) / .11) ** 2); gap = ins * max(math.exp(-((g_ + .17) / .13) ** 2), .55 * math.exp(-((g2 + .13) / .09) ** 2)) # the gill cover: a raised plate with a smaller one before it, a gap behind each
            e = math.hypot(x - EYE[0], z - EYE[1]) / 1.24; d += .018 * math.exp(-((e - .64) / .10) ** 2) * flank - .045 * math.exp(-((e - .53) / .05) ** 2) * flank + (.055 * max(0, 1 - (e / .52) ** 2) ** .5 * flank if e < .52 else 0)
            mouth = z + .24 + .13 * (16 - x) + .06 * max(0, 14.3 - x) ** 2; in_ = lift_(x - 12.35, 9); d -= .20 * math.exp(-(mouth / .075) ** 2) * in_ * max(flank, .45); gap = max(gap, .95 * math.exp(-(mouth / .085) ** 2) * in_); w_ = .10 + .055 * (15.2 - x); jaw = (mouth - w_ - .03) / max(.05, w_); j_ = lift_(x - 12.15, 14) * lift_(15.0 - x, 6) * flank; d += .080 * max(0, 1 - jaw ** 4) ** .5 * j_ if abs(jaw) < 1 else 0.; d -= .045 * math.exp(-((mouth - 2 * w_ - .08) / .06) ** 2) * j_; d += .045 * math.exp(-((mouth + .19) / .13) ** 2) * in_ * flank; # it opens back to behind the eye, the jaw bone lies over its corner
            d -= .10 * math.exp(-(math.hypot(x - 15.0, z - .62) / .11) ** 2) * flank
            d += (.035 * N3(p * .7) + .012 * N3(p * 2.1)) * min(1, max(0, (e - .55) / .35)); nrm = Vector((0, s_ / max(Z, .2), c_ / max(H, .2))).normalized(); p += nrm * d * min(1, H); V.append(tuple(p)); A.append((0., gap, max(0., 1 - e / .62) if flank > .5 else 0.)) # how near the middle of the eye: falls evenly, so its rim stays round
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(nx) for j in range(n)] + [tuple(range(n))[::-1], tuple(range(nx * n, nx * n + n))]; o = quads(V, F, m, True, 3.); tag(o, 'trout', A); o['tris'] = 2300
    def fin(foot, ends, rays, out=(0, 1, 0), wave=.17, thick=.013, tris=150): # skin between rays; every ray splits before the edge, and the edge is a little ragged
        foot, ends = path(*foot, n=10), path(*ends, n=10); K, R = 12, 4 * rays; pick = lambda P, t: P[min(len(P) - 2, int(t * (len(P) - 1)))].lerp(P[min(len(P) - 1, int(t * (len(P) - 1)) + 1)], t * (len(P) - 1) - min(len(P) - 2, int(t * (len(P) - 1)))); out = Vector(out); V, A = [], []; sd = rnd(0, 50)
        for side in (1, -1):
            for i in range(R + 1):
                t = i / R; a, b = pick(foot, t), pick(ends, t); long = 1 - .022 * abs(cos(pi * t * rays)) + .035 * N3(Vector((t * rays * .8, sd, 0)))
                for k in range(K + 1): s = k / K; p = a.lerp(b, s * long); V.append(tuple(p + out * (wave * s * N3(Vector((t * 3.2, s * 2.2, sd))) * 2.4 + side * thick * (1 - .75 * s) * (.8 + .2 * abs(sin(pi * t * rays)))))); A.append((1., t * rays * (1 + .0 * s), s))
        c = (R + 1) * (K + 1); I = lambda i, k: i * (K + 1) + k; F = [(I(i, k), I(i + 1, k), I(i + 1, k + 1), I(i, k + 1)) for i in range(R) for k in range(K)]; F = F + [tuple(q + c for q in f_[::-1]) for f_ in F]; E = [I(0, k) for k in range(K + 1)] + [I(i, K) for i in range(1, R + 1)] + [I(R, k) for k in range(K - 1, -1, -1)]; F += [(a_, b_, b_ + c, a_ + c) for a_, b_ in zip(E, E[1:])]; o = quads(V, F, m, True, 1.2); tag(o, 'trout', A); o['tris'] = tris; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    fin([(-12.5, 0, 1.0), (-12.9, 0, .5), (-13., 0, 0), (-12.9, 0, -.5), (-12.5, 0, -1.0)], [(-16.0, 0, 3.55), (-16.1, 0, 2.6), (-15.55, 0, .1), (-16.0, 0, -2.5), (-15.9, 0, -3.35)], 17, tris=330)
    fin([(3.5, 0, 2.6), (1.4, 0, 2.65), (-1.1, 0, 2.3)], [(2.2, 0, 4.7), (1.3, 0, 5.25), (-.4, 0, 4.9), (-2.3, 0, 3.6), (-2.5, 0, 3.0)], 11, tris=220); fin([(-7.5, 0, 1.35), (-8.4, 0, 1.15)], [(-8.5, 0, 2.35), (-9.3, 0, 2.6), (-9.55, 0, 1.95)], 4, tris=60, wave=.02)
    fin([(-5.8, 0, -1.65), (-7.1, 0, -1.4), (-8.4, 0, -1.15)], [(-6.9, 0, -3.6), (-7.9, 0, -4.05), (-9.1, 0, -3.1), (-9.5, 0, -2.0)], 9, tris=160)
    for s in (1, -1):
        fin([(8.7, 1.25 * s, -2.0), (8.5, 1.45 * s, -1.65), (8.2, 1.55 * s, -1.25)], [(6.6, 2.2 * s, -3.75), (5.2, 2.9 * s, -3.8), (4.4, 3.1 * s, -3.0), (4.7, 2.7 * s, -1.9)], 10, (0, .75, .66 * s), thick=.010, tris=170); fin([(-.7, .55 * s, -2.55), (-1.2, .75 * s, -2.45), (-1.7, .85 * s, -2.3)], [(-2.2, 1.3 * s, -4.1), (-3.2, 1.7 * s, -4.15), (-3.8, 1.8 * s, -3.4), (-3.4, 1.5 * s, -2.8)], 7, (0, .8, .6 * s), thick=.009, tris=120)
    goods.bake('Fish'); level(parts[0]); me = parts[0].data; P = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', P); k = np.clip((16 - P[::3] * 100) / 32, 0, 1); c = me.color_attributes.new('Flap', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.stack([k, k * 0, k * 0, k * 0 + 1], 1).ravel()); me.color_attributes.active_color = c

# ---- bast: ribbons torn from under the bark, dried, tied with one of their own
def bast(g):
    own(g); u, v, tone = g.attr('ribbon'); a, b = g.fog(6., 6, .62, stretch=(2, 1, 1)), g.fog(1.6, 7, .68, off=4., stretch=(3, 1, 1)); f = g.fog(.17, 6, .72, stretch=(26, 1, 1)); h = g.fog(.045, 3, .6, stretch=(50, 1, 1)); c = g.mix(g.ramp(tone, .1, .9), (.205, .130, .066), (.46, .345, .205)); c = g.mix(g.mul(g.ramp(a, .42, .64), .6), c, (.225, .115, .052)); c = g.mix(g.mul(g.ramp(f, .50, .72), .65), c, (.60, .49, .32)); c = g.mix(g.mul(g.ramp(f, .47, .30), .75), c, (.085, .046, .022)); c = g.mix(g.mul(g.ramp(b, .60, .72), g.ramp(tone, .6, .2), .75), c, (.060, .036, .022)); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(1.2), .15, .8)), .28), c, (.040, .022, .011)); return c, g.ramp(f, .3, .7, .90, .68), 0., g.add(g.mul(f, .075), g.mul(h, .02))
def ribbon(points, wide, m, twist=0., curl=.3, thick=.05, tone=.5, start=None): # a flat strip, thicker in its middle, its sides turned up a little
    P = [Vector(p) for p in points]; n = len(P); V, A, O = [], [], []; way_ = lambda i: (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); s = Vector(start) if start else way_(0).orthogonal(); L = 0.; q = rnd(0, 200)
    for i in range(n):
        w = way_(i); s = (s - w * s.dot(w)).normalized(); L += (P[i] - P[i - 1]).length if i else 0; t = i / (n - 1); a = twist * t; e = s * cos(a) + w.cross(s) * sin(a); up = w.cross(e); W = wide(t) if callable(wide) else wide
        for k, h in ((-1, 1), (0, 1), (1, 1), (1, -1), (0, -1), (-1, -1)): V.append(tuple(P[i] + e * k * W / 2 + up * (curl * W * abs(k) * .5 + h * thick * (1 if k == 0 else .35)))); A.append((t, k, tone)); O.append((L + q * 7, k * W / 2 + q, h * .1 + q * 3))
    F = [(i * 6 + j, i * 6 + (j + 1) % 6, i * 6 + 6 + (j + 1) % 6, i * 6 + 6 + j) for i in range(n - 1) for j in range(6)] + [tuple(range(6))[::-1], tuple(range(6 * n - 6, 6 * n))]; o = quads(V, F, m, True, 1.); tag(o, 'ribbon', A); tag(o, 'own', O); return o
@piece('Fiber')
def f():
    m = stuff('bast', bast, 0)
    for i in range(74):
        thread = i > 43; a, r = rnd(0, 2 * pi), math.sqrt(random.random()); y, z = 1.95 * r * cos(a), 1.75 + 1.3 * r * sin(a); L = [rnd(8.5, 14.) for _ in 'ab']; e = [rnd(1.25, 2.05) for _ in 'ab']; sag = [rnd(-.9, .1) for _ in 'ab']; q = []
        for x, s in ((-L[0], 0), (-L[0] * .72, 0), (-L[0] * .4, 0), (0, 0), (L[1] * .4, 1), (L[1] * .72, 1), (L[1], 1)): k = abs(x) / 14.; far = min(1, abs(x) / L[s]); q.append((x, y * (.78 + (e[s] - .78) * far) + 1.5 * k * N3(Vector((i * 3.1, x * .21, 1))), max(.16, 1.75 + (z - 1.75) * (.85 + (e[s] - .85) * far) + sag[s] * far + .8 * k * N3(Vector((i * 1.7, x * .24, 5))))))
        w = rnd(.05, .10) if thread else rnd(.35, 1.15); ribbon(path(*q, n=1 if thread else 2), lambda t, w=w: w * (1 - .7 * abs(2 * t - 1) ** 5), m, rnd(-2.6, 2.6), rnd(-.4, .5), .03 if thread else .045, rnd(0, 1), (0, cos(a + 1.57), sin(a + 1.57)))
    for j, x0 in enumerate((-.55, .1, .6)): ribbon([(x0 + .16 * sin(b * 2 + j) + .10 * b / 6.28, (1.82 + .05 * j) * cos(b), 1.72 + (1.42 + .05 * j) * sin(b)) for b in [2 * pi * k / 22 for k in range(23)]], .85 - .12 * j, m, 0., -.12, .06, .12 + .1 * j, (1, 0, 0))
    ribbon(path((-1.15, .85, 2.75), (-.55, .9, 3.28), (.15, .95, 3.42), (.85, .9, 3.28), (1.35, .85, 2.75), n=3), .95, m, 0., -.25, .10, .12, (0, 1, 0)) # the end drawn under itself
    for s in (1, -1): ribbon(path((.2, .9, 3.2), (.2 + s * 1.2, 1.7, 3.5), (.4 + s * 2.4, 2.9, 2.5), (.6 + s * 3.1, 3.7, .9), n=4), lambda t: .75 - .35 * t, m, s * 1.4, .2, .05, .2, (1, 0, 0))
    goods.bake('Fiber', margin=.0016)

# ---- rope: three strands of hemp laid round each other
def hemp(g):
    own(g); lie, tone, _ = g.attr('strand'); a, b = g.fog(9., 6, .6), g.fog(1.6, 6, .65, off=4.); f = g.fog(.15, 5, .70, .3, stretch=(14, 1, 1)); c = g.mix(a, (.225, .150, .078), (.36, .265, .155)); c = g.mix(g.mul(g.ramp(f, .50, .70), .60), c, (.56, .455, .305)); c = g.mix(g.mul(g.ramp(f, .46, .30), .65), c, (.090, .056, .028)); c = g.mix(g.mul(g.ramp(b, .55, .70), .35), c, (.150, .100, .055)); c = g.mix(g.mul(g.ramp(lie, .62, .15), .9), c, (.045, .027, .014)); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(1.3), .15, .8)), .22), c, (.050, .031, .017)); return c, g.ramp(f, .3, .7, .95, .78), 0., g.add(g.mul(f, .075), g.mul(b, .02))
def laid_rope(points, r, m, tris, turn=5.6, ring=30, step=.16, hairs_=0): # turn: how many radii of length to one turn of a strand
    P = [Vector(p) for p in points]; L = [0.]; [L.append(L[-1] + (q - p).length) for p, q in zip(P, P[1:])]; n = max(8, int(L[-1] / step / (r / .98))); at_ = [np.interp(np.linspace(0, L[-1], n), L, [p[k] for p in P]) for k in range(3)]; Q = [Vector(p) for p in zip(*at_)]; up = None; V, A, O = [], [], []; sd = rnd(0, 90); wisps = []
    for i, p in enumerate(Q):
        w = (Q[min(i + 1, n - 1)] - Q[max(i - 1, 0)]).normalized(); up = w.orthogonal().normalized() if up is None else (up - w * up.dot(w)).normalized(); s_ = w.cross(up); u = L[-1] * i / (n - 1); ph = u / (turn * r) * 2 * pi
        for j in range(ring):
            a = 2 * pi * j / ring; b = (a - ph) * 3 / (2 * pi) + 99; k = b % 1 - .5; lobe = math.sqrt(max(0, 1 - (1.96 * abs(k)) ** 2)); q = r * (.68 + .32 * lobe) * (1 + .05 * N3(Vector((u * .35 / r, math.floor(b) % 3 * 5, sd)))); d = up * cos(a) + s_ * sin(a); V.append(tuple(p + d * q)); A.append((lobe, 0, 0)); O.append((u * 1.25 + 40 * (math.floor(b) % 3) + sd, k * 2.1 * r + 9 * (math.floor(b) % 3), sd * 3))
            if hairs_ and lobe > .7 and random.random() < hairs_: wisps.append((p + d * q * .97, d, (w * random.choice((-1, 1)) + d * rnd(.25, .8) + (up * rnd(-1, 1) + s_ * rnd(-1, 1)) * .4).normalized()))
    F = [(i * ring + j, i * ring + (j + 1) % ring, (i + 1) * ring + (j + 1) % ring, (i + 1) * ring + j) for i in range(n - 1) for j in range(ring)] + [tuple(range(ring))[::-1], tuple(range((n - 1) * ring, n * ring))]; o = quads(V, F, m, True, 3.); tag(o, 'strand', A); tag(o, 'own', O); o['tris'] = tris
    if wisps: # loose ends that stand off it
        V, F = [], []
        for p, d, w in wisps:
            e = w.cross(d).normalized() * .022; l = rnd(.5, 1.3); i = len(V); V += [tuple(q) for q in (p - e, p + e, p + w * l * .6 + d * .05, p + w * l + d * rnd(-.25, .15))]; F += [(i, i + 1, i + 2), (i + 2, i + 1, i), (i, i + 2, i + 3), (i + 3, i + 2, i)]
        o = mesh('wisps', V, F, m, [(0, 0)] * (3 * len(F))); parts.append(o); tag(o, 'strand', [(1, 0, 0)] * len(o.data.vertices)); mark(o, Vector((3, 1, 0)))
@piece('Rope')
def f(): # a coil, tied in two places with a thinner cord
    m = stuff('hemp', hemp, 0); q = []; R = 7 * 40
    for i in range(R + 1):
        a = i * 2 * pi / 40; turn = a / (2 * pi); lay = int(turn) % 7; k = turn % 1; k = k * k * (3 - 2 * k); off = lambda l: (.95 if l % 2 else -.75) + .5 * N3(Vector((l * 3.3, 1, 0))); r = 9.4 + off(lay) * (1 - k) + off(lay + 1) * k + .32 * sin(a * 3 + lay) + .5 * N3(Vector((a * .5, 3, 1))); q.append((r * cos(a), r * sin(a) * .93, 1.05 + turn * 1.0 + .22 * sin(a * 2 + lay * 1.7) + .35 * N3(Vector((a * .6, 8, 1)))))
    end = Vector(q[-1]); q += [tuple(end + Vector(d)) for d in ((-.3, 1.5, .1), (-1.0, 2.9, -.2), (-2.1, 4.1, -.8), (-3.4, 4.9, -1.5))]; laid_rope(path(*q, n=2), .96, m, 6000, hairs_=.007)
    for a in (.62, 3.6): # five turns side by side, and the end tucked under
        c = Vector((cos(a) * 9.35, sin(a) * 8.75, 4.65)); d = Vector((cos(a), sin(a), 0)); e = Vector((-sin(a), cos(a), 0)); laid_rope([c + e * (-1.7 + 3.4 * b / (10 * pi) + .12 * sin(b * 1.3)) + d * 2.55 * cos(b) + Vector((0, 0, 4.95 * sin(b) * (1 - .10 * abs(cos(b)))))  for b in [k * pi / 11 for k in range(111)]], .36, m, 1100, ring=18, step=.3)
    goods.bake('Rope', margin=.0016, reach=.25)

# ---- berries: blue under a dull bloom that is rubbed off in places, with the little crown where the flower was
def berry_(g):
    ripe, top_, _ = g.attr('berry'); own(g); a, b, f = g.fog(.7, 5, .6), g.fog(.28, 6, .68, off=3.), g.fog(.07, 4, .66); skin = g.mix(ripe, (.150, .016, .040), g.mix(a, (.010, .010, .030), (.024, .018, .058))); bloom = g.ramp(g.add(a, g.mul(g.sub(b, .5), .8)), .36, .58); c = g.mix(g.mul(bloom, g.ramp(ripe, .2, .9, .25, .78)), skin, g.mix(f, (.085, .110, .205), (.165, .200, .315))); c = g.mix(g.mul(g.ramp(b, .62, .70), .4), c, (.030, .022, .050)); c = g.mix(g.ramp(top_, .78, .95), c, g.mix(f, (.030, .019, .016), (.085, .055, .040))); return c, g.mix(bloom, .30, .68), 0., g.add(g.mul(f, .006), g.mul(b, .012))
def berries(places, m): # places: (middle, size, ripeness)
    for c, s, ripe in places:
        t = Matrix.Rotation(rnd(-.9, .9), 3, 'X') @ Matrix.Rotation(rnd(-.9, .9), 3, 'Y'); c = Vector(c); seg = (10, 8); sd = rnd(0, 50); H = []
        def skin(d):
            r = math.hypot(d.x, d.y); star = .5 + .5 * cos(5 * math.atan2(d.y, d.x)); p = Vector((d.x, d.y, d.z * .86)) * (1 + .05 * N3(d * 1.3 + Vector((sd, 0, 0)))); crown = 0.
            if d.z > 0: p.z += .10 * math.exp(-((r - .36) / .07) ** 2) * (.35 + .65 * star) - .20 * max(0, 1 - (r / .32) ** 2); crown = 1 - max(0, r - .30) / .5
            H.append(crown); return c + t @ p * s
        o = lump(skin, m, seg); tag(o, 'berry', [(ripe, max(0, h), 0) for h in H]); mark(o, Vector((sd * 3, sd, 2)))
@piece('Berry')
def f():
    got = was('Berry'); old = pull(got, 'Berry'); at = [(sum(p, Vector()) / len(p), max((q - sum(p, Vector()) / len(p)).length for q in p)) for p in islands(old)]; bpy.data.objects.remove(old); P = []
    for c, s in at:
        P.append((c, s * rnd(.80, 1.10), 1. if random.random() < .82 else rnd(0, .5)))
        if random.random() < .45: a = rnd(0, 6.28); P.append((c + Vector((cos(a), sin(a), rnd(-.7, .2))).normalized() * s * 1.75, s * rnd(.65, .95), 1. if random.random() < .7 else rnd(0, .6)))
    m = stuff('berry', berry_, 0); wood = next(o for k, o in got.items() if 'bark' in k); tree = BVHTree.FromObject(wood, bpy.context.evaluated_depsgraph_get()); hung = [] # every berry hangs on a stalk of its own: some had stood in the air
    for c, s, ripe in P:
        to = tree.find_nearest(c * .01)[0] * 100; far = (c - to).length; way_ = (c - to) / max(far, 1e-6)
        if not 1.4 * s < far < 2.3 * s: far = s * rnd(1.45, 2.1); c = to + way_ * far
        hung.append((c, s, ripe))
        if far > s * 1.02: o = pipe(path(to - way_ * .03, to.lerp(c, .5) + Vector((0, 0, .10 * far)), c - way_ * s * .85, n=3), .055, m, 5); tag(o, 'berry', [(.0, 1., 0)] * len(o.data.vertices)); mark(o, Vector((0, 0, 0)))
    P = hung
    berries(P, m); with_('Berry', 1024, list(got.values()), reach=.12)

# ---- the trap: a slab of split stone in the place of one that had been stretched
def slate(g): # grey stone in thin beds, lichen on what lay open
    own(g); x, y, z = g.xyz; a, b, f = g.fog(22., 8, .62), g.fog(5., 8, .68, off=5.), g.fog(.9, 7, .72); fine = g.fog(.22, 5, .7); beds = g.fog(1.6, 6, .62, .4, 3., (16, 16, 1)); c = g.mix(a, (.115, .108, .098), (.235, .222, .200)); c = g.mix(g.mul(g.ramp(beds, .44, .62), .55), c, (.29, .27, .235)); c = g.mix(g.mul(g.ramp(b, .54, .72), .5), c, (.165, .115, .072)); c = g.mix(g.mul(g.ramp(f, .54, .72), .55), c, (.36, .345, .315)); c = g.mix(g.mul(g.ramp(f, .46, .30), .6), c, (.050, .047, .043)); c = g.mix(g.mul(g.ramp(fine, .58, .72), .35), c, (.44, .42, .38))
    up = g.new('NewGeometry'); n = g.new('SeparateXYZ'); g.put(n.inputs[0], up.outputs['Normal']); open_ = g.ramp(n.outputs[2], .2, .8); ring = g.add(g.cells(7.5, warp=.8), g.mul(g.sub(g.fog(1.1, 7, .72, off=9.), .5), .75)); moss = g.mul(open_, g.ramp(ring, .30, .22), g.ramp(g.fog(14., 5, off=13.), .46, .56)); c = g.mix(g.mul(moss, .8), c, g.mix(f, (.24, .255, .175), (.46, .47, .36))); rust_ = g.mul(open_, g.ramp(g.add(g.cells(5., warp=.8, stretch=(1, 1.2, 1)), g.mul(g.sub(f, .5), .5)), .16, .11), g.ramp(g.fog(17., 4, off=31.), .54, .62)); c = g.mix(g.mul(rust_, .8), c, (.42, .19, .045)); c = g.mix(g.mul(g.edge(.45), .45), c, (.42, .40, .36)); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(4.), .2, .85)), .5), c, (.045, .038, .030))
    return c, g.ramp(f, .3, .7, .96, .80), 0., g.add(g.mul(f, .22), g.add(g.mul(fine, .05), g.add(g.mul(beds, .30), g.mul(moss, .06))))
@piece('Trap')
def f():
    got = was('Trap'); old = pull(got, 'Fieldstone'); bait = pull(got, 'Berry'); [bpy.data.objects.remove(o) for o in (old,)]; at = [sum(p, Vector()) / len(p) for p in islands(bait)]; bpy.data.objects.remove(bait)
    o = rock((90., 56., 19.), stuff('slate', slate, .3), 2200, 7, [((0, 0, 1), .80), ((.04, .03, -1), .80), ((1, .15, 0), .86), ((-1, .3, .1), .84), ((.2, 1, 0), .84), ((-.1, -1, .1), .86), ((.8, -.9, 0), .92)], .80, .055, .020, 3, None, .75, grit=4.); put(o, (-8, 0, 26), (0, -.52, 0)); berries([(c + Vector((0, 0, .1)), rnd(.75, 1.0), 1. if random.random() < .8 else .3) for c in at], stuff('berry', berry_, 0)); with_('Trap', 2048, list(got.values()), reach=.9)

# ---- the bed: a sack of straw, a pillow and the turned sheet, of washed, unbleached linen
def washed(g):
    a, b, f = g.fog(26., 6, .6), g.fog(6., 7, .64, off=3.), g.fog(.5, 5, .6); fold, tone, _ = g.attr('cloth'); weave = g.photo('rough_linen', 'Diffuse', 26.); w = g.grey(weave); c = g.mix(tone, (.36, .30, .215), (.49, .435, .345)); c = g.mix(g.mul(g.ramp(a, .42, .68), .5), c, (.39, .315, .215)); c = g.mix(g.mul(g.ramp(b, .58, .74), .40), c, (.33, .255, .165)); c = g.mix(g.ramp(w, .20, .55, .42, .0), c, (.20, .15, .095)); c = g.mix(g.ramp(w, .45, .75, .0, .35), c, (.60, .54, .435)); c = g.mix(g.mul(g.ramp(fold, .45, 1.), .30), c, (.25, .19, .125)); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(7.), .15, .9)), .22), c, (.115, .080, .050)); return c, .93, 0., g.add(g.mul(w, .10), g.mul(f, .05))
def cushion(c, half, m, tris, plump, seam=True, tone=.5, deep=1., seg=(300, 190), press=None): # a sewn sack: flat along the seam, drawn in between its corners, creased where it is pulled
    c, (X, Y, Z) = Vector(c), half; A = []; sd = rnd(0, 60)
    def skin(d):
        a = math.atan2(d.y, d.x); r = math.hypot(d.x, d.y); e = 5.; k = (abs(cos(a)) ** e + abs(sin(a)) ** e) ** (-1 / e); rr = math.asin(min(1, r)) / (pi / 2); x, y = cos(a) * k * rr, sin(a) * k * rr; edge = max(abs(x), abs(y)); mid = 1 - .055 * ((1 - x * x) * (abs(y) > abs(x)) + (1 - y * y) * (abs(x) >= abs(y))) * edge ** 4; p = Vector((x * X * mid, y * Y * mid, 0)); h = max(0, (1 - abs(x) ** plump) * (1 - abs(y) ** plump)) ** .55; q = Vector((p.x, p.y, sd))
        pull_ = sin(a * 26 + 5 * N3(Vector((a * 3, sd, 0)))) * max(0, edge - .45) * 1.5 * (.5 + abs(N3(Vector((a * 4, sd, 3))))) # drawn from the seam
        warp = Vector((N3(q * .06), N3(q * .06 + Vector((9, 0, 0))), 0)) * 9; cr = crease((q + warp) * .075, 5) * .9 + crease((q + warp) * .15 + Vector((4, 4, 0)), 6) * .5; bump = (1.1 * N3(q * .09) + .55 * N3(q * .22)) * h; up = 1 if d.z >= 0 else -1; z = Z * h * up + up * deep * (bump + .55 * pull_ * min(1, h * 2) - .75 * cr * min(1, h * 1.6)); p.z = z
        if press: p.z += press(p) * (up > 0) * h
        A.append((min(1, cr), tone, 0)); return c + p
    o = lump(skin, m, seg); tag(o, 'cloth', A); o['tris'] = tris
    if seam: # a thin welt where its two sides are sewn
        q = []; 
        for i in range(121): a = 2 * pi * i / 120; k = (abs(cos(a)) ** 5 + abs(sin(a)) ** 5) ** -.2; x, y = cos(a) * k, sin(a) * k; mid = 1 - .055 * ((1 - x * x) * (abs(y) > abs(x)) + (1 - y * y) * (abs(x) >= abs(y))); q.append(c + Vector((x * X * mid, y * Y * mid, .25 * sin(a * 9))))
        o = pipe(q, .55, m, 6); tag(o, 'cloth', [(.3, tone * .8, 0)] * len(o.data.vertices))
    return o
@piece('Bed')
def f():
    got = was('Bed'); old = pull(got, 'linen'); P = islands(old); box_ = [[f_(q[k] for q in p) for k in range(3) for f_ in (min, max)] for p in P]; print('WW linen', [[round(c) for c in b] for b in box_], flush=True); bpy.data.objects.remove(old); m = stuff('washed', washed, .1)
    cushion((0, 0, 44.6), (94, 43.5, 7.8), m, 3000, 9., tone=.25, deep=1.1, seg=(360, 240)); head = lambda p: -4.2 * math.exp(-((p.x - 1) / 9.) ** 2 - ((p.y + 2) / 13.) ** 2); k = len(parts); cushion((0, 0, 0), (18.5, 32, 7.6), m, 2600, 3.2, tone=.75, deep=1.15, press=head); moved(k, T(-71, 1, 57.6, .05) @ Matrix.Rotation(-.07, 4, 'Y'))
    # the sheet, turned back over the blanket; it follows the blanket's own shape
    def over(u, v): # u along the bed, v across it
        s = (v - .5) * 125; y = max(-45.6, min(45.6, s)); drop = max(0, abs(s) - 45.6); x = -43 + 17.5 * u + 1.6 * n2(v * 6, 3) * (u > .5) + 1.2 * n2(v * 9, 7) * (u < .5); lip = math.exp(-((u - .02) / .07) ** 2) + .8 * math.exp(-((u - .98) / .05) ** 2); q = Vector((x, s, 2.)); w = Vector((N3(q * .07), N3(q * .07 + Vector((5, 0, 0))), 0)) * 7; cr = crease((q + w) * .085, 5); z = 55.3 + 1.3 * n2(x / 16, y / 13) + .9 * n2(x / 7, y / 21, 3) + .75 * lip + .40 * n2(x / 5, y / 6, 9) - .6 * cr; out = math.copysign(min(2.6, drop) + 1.2 * abs(n2(x / 8, 5 if s > 0 else 9)) * min(1, drop / 8), s) if drop else 0; z = z - max(0, drop - .9); return Vector((x, y + out, z)), cr
    nu, nv = 60, 300; V, A = [], []
    for side in (1, -1):
        for i in range(nu + 1):
            for j in range(nv + 1): p, cr = over(i / nu, j / nv); a, b = over(min(1, i / nu + .01), j / nv)[0], over(i / nu, min(1, j / nv + .003))[0]; n_ = (a - p).cross(b - p) if i < nu and j < nv else Vector((0, 0, 1)) if abs(j / nv - .5) < .36 else Vector((0, 1 if j / nv > .5 else -1, 0)); V.append(tuple(p + n_.normalized() * side * .38)); A.append((cr, .9, 0))
    c = (nu + 1) * (nv + 1); I = lambda i, j: i * (nv + 1) + j; F = [(I(i, j), I(i + 1, j), I(i + 1, j + 1), I(i, j + 1)) for i in range(nu) for j in range(nv)]; F += [tuple(q + c for q in f_[::-1]) for f_ in F]; rim = [(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] + [(i, nv) for i in range(nu, 0, -1)] + [(0, j) for j in range(nv, 0, -1)]; F += [(I(*b), I(*a), c + I(*a), c + I(*b)) for a, b in zip(rim, rim[1:] + rim[:1])]; o = quads(V, F, m, True, 1.4); tag(o, 'cloth', A); o['tris'] = 1900; with_('Bed', 2048, list(got.values()), reach=1.6, margin=.0015, split=(-20, 35),
        cut=lambda c, n: 46 < c.z < 54 and -22 < c.x < 88 and abs(c.y) < 38 and n.z > .5, small=lambda c, n: n.z < -.6) # what lies under the blanket, and what looks to the ground

# ---- the coat: its hide creased and worn where arms and body bend
def hide_(g):
    fold, _, _ = g.attr('cloth'); a, b, f = g.fog(17., 7, .64), g.fog(4., 7, .68, off=3.), g.fog(.5, 6, .7); grain = g.cells(.42, 'DISTANCE_TO_EDGE', .6); nap = g.fog(1.1, 6, .7, off=12.); c = g.mix(a, (.105, .052, .026), (.215, .118, .062)); c = g.mix(g.mul(g.ramp(b, .50, .72), .55), c, (.29, .175, .100)); c = g.mix(g.mul(g.ramp(b, .44, .28), .5), c, (.060, .030, .017)); c = g.mix(g.mul(g.ramp(nap, .52, .70), .35), c, (.31, .20, .125)); c = g.mix(g.mul(g.ramp(fold, .35, 1.), .5), c, (.052, .027, .016)); c = g.mix(g.mul(g.edge(.7), .5), c, (.36, .245, .160)); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(4.), .2, .85)), .24), c, (.034, .017, .010)); return c, g.add(g.ramp(b, .3, .7, .92, .66), g.mul(g.sub(f, .5), .15)), 0., g.add(g.mul(g.ramp(grain, 0, .16), .030), g.add(g.mul(f, .06), g.mul(nap, .05)))
@piece('Coat')
def f():
    got = was('Coat'); o = pull(got, 'leather'); have = sum(len(p.vertices) - 2 for p in o.data.polygons); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); back = bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)['faces']; bmesh.ops.triangulate(b, faces=back, ngon_method='BEAUTY'); bmesh.ops.recalc_face_normals(b, faces=b.faces) # it had no back: whoever turned it over looked into an empty shell
    while len(b.verts) < 60000: bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if e.calc_length() > .006] or b.edges, cuts=1, use_grid_fill=True)
    b.to_mesh(o.data); b.free(); me = o.data; me.materials.clear(); me.materials.append(stuff('coathide', hide_, .15)); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); co, A = [], []
    for v in me.vertices:
        p = v.co * 100; arm = min(1, max(0, (abs(p.y) - 26) / 8)); q = Vector((p.x * .045, p.y * (.10 + .10 * arm), 0)); w = Vector((N3(p * .05), N3(p * .05 + Vector((7, 0, 0))), 0)) * .55; c = crease(q + w, 4); c2 = crease((q + w) * 2.3 + Vector((3, 0, 0)), 5); up = max(0, v.normal.z); k = min(1, max(0, p.z / 3)); d = (1.1 * N3((q + w) * 1.4) - 1.15 * c - .5 * c2) * up * k; co += (v.co + v.normal * d * .01)[:]; A.append((min(1, c + .5 * c2), 0, 0))
    me.vertices.foreach_set('co', co); me.update(); tag(o, 'cloth', A); o['tris'] = max(5200, have); parts.append(o); with_('Coat', 2048, list(got.values()), reach=1.2, margin=.0025, gap='SCALED')

# ---- water that is clear over dark wet wood, not paint
@piece('Water')
def f():
    got = was('Water'); o = pull(got, 'WaterSkin'); o.data.materials.clear(); o.data.materials.append(flat('WaterSkin', (.014, .017, .011), .03)); parts.extend([*got.values(), o])

# ---- the case of the model: anodised metal, turned dull by hands
def anodised(g):
    a, b, f = g.fog(9., 7, .62), g.fog(2., 7, .7, off=3.), g.fog(.16, 5, .66); brush = g.fog(.05, 4, .6, stretch=(1, 160, 1)); c = g.mix(a, (.060, .064, .070), (.080, .085, .092)); c = g.mix(g.mul(g.sub(brush, .5), .5), c, (.12, .125, .13)); scar = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(g.fog(2.6, 3, .5, 1.6, 9., (1, 5, 1)), .5)), .0035, .001), g.ramp(g.fog(4., 4, off=22.), .55, .62)); bare = g.top(g.mul(g.edge(.14), g.ramp(b, .42, .56)), g.mul(scar, .7)); c = g.mix(bare, c, (.52, .53, .54)); grime = g.sub(1, g.ramp(g.hollow(1.2), .25, .85)); c = g.mix(g.mul(grime, .6), c, (.020, .018, .015)); return c, g.mix(bare, g.add(g.ramp(b, .3, .7, .42, .58), g.mul(g.sub(brush, .5), .12)), .30), 1., g.add(g.mul(f, .003), g.mul(bare, -.006))
@piece('Model')
def f():
    got = was('Model'); o = pull(got, 'CaseAlu'); o.data.materials.clear(); o.data.materials.append(stuff('anodised', anodised, .06)); parts.append(o)
    for x, y, l, w in ((-5.86, 0, .52, 17.44), (5.86, 0, .52, 17.44), (0, -8.46, 11.2, .52), (0, 8.46, 11.2, .52)): goods.soften(goods.box((x, y, 8.02), (l, w, .52), o.data.materials[0]), .09) # a thin frame round the glass
    s = got['GX_ModelScreen'] if 'GX_ModelScreen' in got else next(v for k, v in got.items() if 'ModelScreen' in k); s.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .10; b = bmesh.new(); b.from_mesh(s.data); bmesh.ops.subdivide_edges(b, edges=b.edges, cuts=5, use_grid_fill=True) # the glass is all but flat, half a millimetre higher in its middle: one calm piece of sky lies on it
    for v in b.verts: x, y = v.co.x / .056, v.co.y / .082; v.co.z += .0004 * (1 - (x * x + y * y) / 2)
    b.to_mesh(s.data); b.free(); s.data.polygons.foreach_set('use_smooth', [True] * len(s.data.polygons)); with_('Model', 1024, list(got.values()))

if __name__ == '__main__': run()
