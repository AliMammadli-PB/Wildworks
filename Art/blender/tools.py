"""What the hand holds: a true stone axe and a smith's hammer, in place of the steel hatchet and the science fiction one.
  blender -b -P Art/blender/tools.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb and Icon_<Name>.png, as found.py does.
The hand knows a tool by its shaft: StoneAxe keeps the shaft of wooden_axe_03 point for point (drawn with the butt at z -22.4, moved to 0 on the way out) and its edge 12.3 out to -Y;
HandHammer has its butt at z -11.9 and a shaft of 1.8 radius, as TrailHammer. Run Tools/tool_sockets.py on them afterwards.
Lantern stands where the camp kit's stood, as tall as that. Shafts and the hammer's head: Poly Haven (CC0); the rest is ours."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from goods import *
import goods, math
pieces.clear()
N_ = noise.noise

def scanned(name, wear=None): # the scan's own pictures as a recipe
    d = SRC / name / 'textures'; f = lambda k: next(p for p in d.iterdir() if k in p.name)
    def make(g):
        im = picture(f('diff')); c = g.pic(im).outputs[0]; s = g.new('SeparateColor'); g.put(s.inputs[0], g.pic(picture(f('arm'), data=True)).outputs[0]); h = g.mul(g.grey(c), .05); r, k = s.outputs[1], s.outputs[2]
        return wear(g, c, r, k, h) if wear else (c, r, k, h)
    return stuff(name, make, .06)
def loose(o): # the bodies a scan is made of
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT'); return list(bpy.context.selected_objects)

def flint(g): # struck to shape: every scar a shallow shell with its ripples, ridges between them worn pale, chalk of the old rind left near the poll
    x, y, z = g.xyz; scar, ridge, rind = g.attr('struck'); a, b, f = g.fog(4., 7, .62, .6), g.fog(1.0, 6, .66, off=4.), g.fog(.22, 5, .66); c = g.mix(a, (.020, .0165, .0125), (.078, .062, .044)); c = g.mix(g.mul(g.ramp(b, .5, .75), .35), c, (.115, .092, .066)); c = g.mix(g.mul(g.ramp(g.fog(.45, 4, off=9.), .60, .70), .4), c, (.17, .145, .108)); band = g.ramp(g.do('ABSOLUTE', g.sub(g.fog(3., 5, .55, 1.4, 17.), .5)), .05, .0); c = g.mix(g.mul(band, .22), c, (.15, .105, .062))
    c = g.mix(g.mul(g.ramp(ridge, .35, 1.), .45), c, (.19, .160, .118)); chalk = g.mul(g.ramp(rind, .35, .65), g.ramp(b, .35, .55)); c = g.mix(chalk, c, g.mix(f, (.21, .175, .125), (.36, .31, .235))); thin_ = g.ramp(y, -10.2, -12.2); c = g.mix(g.mul(thin_, .35), c, (.23, .20, .16)); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(1.2), .2, .85)), .5), c, (.03, .024, .018))
    return c, g.mix(chalk, g.ramp(g.add(b, g.mul(ridge, .15)), .3, .8, .34, .56), .9), 0., g.add(g.mul(g.do('SINE', g.mul(scar, 26.)), .0011), g.add(g.mul(f, .012), g.mul(chalk, f, .05)))
def sinew(g): # strips of rawhide, wetted, wound and dried hard: glassy where thin, stained by hands and smoke
    a, b, f = g.fog(2.2, 6, .65), g.fog(.55, 6, .7, off=5.), g.fog(.10, 4); c = g.mix(a, (.060, .030, .014), (.225, .130, .062)); c = g.mix(g.mul(g.ramp(b, .50, .72), .55), c, (.33, .215, .115)); c = g.mix(g.mul(g.ramp(b, .46, .28), .6), c, (.030, .014, .008)); d = g.sub(1, g.ramp(g.hollow(.6), .2, .9)); c = g.mix(g.mul(d, .9), c, (.018, .010, .006)); return c, g.ramp(b, .3, .7, .34, .66), 0., g.add(g.mul(f, .025), g.add(g.mul(b, .11), g.mul(a, .05)))
def pitch_(g): a = g.fog(.9, 6, .65); return g.mix(a, (.010, .007, .005), (.040, .024, .014)), g.ramp(a, .35, .65, .22, .60), 0., g.mul(a, .16)
@good('StoneAxe', size=2048, at=(.041, 4.346, 22.376)) # the zero of wooden_axe_03 as the game imported it, at the foot of its box: the hands (GenesisPose, HoldOf) are set by that
def f():
    o = scan('wooden_axe_03')[0]; got = sorted(loose(o), key=lambda q: -(max(v.co.z for v in q.data.vertices) - min(v.co.z for v in q.data.vertices))); shaft = got[0]; [bpy.data.objects.remove(q) for q in got[1:]]
    dark = lambda g, c, r, k, h: (g.mix(g.mul(g.sub(1, g.ramp(g.hollow(1.4), .25, .9)), .8), c, (.03, .018, .011)), g.top(r, .42), 0., h)
    shaft.data.materials.clear(); shaft.data.materials.append(scanned('wooden_axe_03', dark)); shaft.data.name = 'shaft'; parts.append(shaft)
    # the blade: a thick lens of flint, struck from both faces along its whole rim. y runs from the poll to the bit
    zc = 33.2; bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7, radius=1); b = bpy.context.object; D = [v.co.copy() for v in b.data.vertices]; off = Vector((4, 9, 2)); lens = lambda q: max(0., 1 - q * q)
    def outline(t): return (2.2 + 2.3 * min(1, t / .74) ** 1.2) * max(0, 1 - max(0, (t - .66) / .35) ** 2.6) ** .5 * (.70 + .30 * min(1, t / .10) ** .5)
    P = []
    for d in D:
        t = .5 - d.y * .5; y = 4.7 - 16.9 * t; rim = math.hypot(d.x, d.z) + 1e-9; s, c_ = d.z / rim, abs(d.x) / rim; h = outline(min(1, t)); e = math.atan2(abs(d.x), d.z) / pi * 2 - 1 # -1 upper rim, +1 lower rim
        w_ = -e; z = h * w_ * (1.06 if w_ < 0 else .94); th = 1.95 * (min(1, t / .10) ** .5) * (1 if t < .42 else max(.0, 1 - ((t - .42) / .58) ** 2.0)) * (.10 + .90 * lens(abs(w_)) ** .62); P.append(Vector((math.copysign(th, d.x) if abs(d.x) > 1e-6 else 0, y + .10 * z * (t > .5) * (t - .5), z)))
    hits = []
    for face in (1, -1):
        for u, big in [(rnd(0, 1), rnd(1.5, 2.7)) for _ in range(20)] + [(rnd(0, 1), rnd(.55, 1.05)) for _ in range(34)] + [(rnd(.36, .64), rnd(.35, .75)) for _ in range(20)]: # u: round the rim, from the poll over the top, the bit (.5) and back
            t = 1 - abs(2 * u - 1) ** .8; h = outline(min(t, .985)); top_ = u < .5; edge_ = t > .90; z = (1 if top_ else -1) * h * (rnd(0, 1) if edge_ else 1.); hits.append((face, Vector((0, 4.7 - 16.9 * t + (big * .35 if edge_ else 0), z * (1 - .22 * big / max(h, 1.)))), big, rnd(.26, .40) * big ** .7, rnd(.8, 1.35)))
    V, A = [], []
    for p in P:
        face = 1 if p.x >= 0 else -1; best, second, far = 0., 0., 0.
        for f_, c, R, dep, long_ in hits:
            if f_ != face: continue
            q = math.hypot((p.y - c.y) * long_, p.z - c.z) / R
            if q < 1:
                k = dep * (1 - q ** 3)
                if k > best: second, best, far = best, k, q * R
                elif k > second: second = k
        q = p + off; k = min(1, abs(p.x) / .5); x = p.x - face * min(abs(p.x) * .82, best * (.35 + .65 * k)); r_ = 1 - min(1, (best - second) / .05) if best > .015 else 0.; n_ = N_(q * .5) * .22 + N_(q * 1.6) * .05; V.append(Vector((x + face * n_ * k, p.y + .20 * N_(Vector((p.z * 1.9, 3, face))) * (p.y < -9) + .10 * N_(q * 2.2), p.z + .16 * N_(Vector((p.y * 1.7, 7, 0))) * (1 - k) + zc))); A.append((far, r_, max(0, (p.y - 1.) / 3.7) + .5 * N_(q * .45)))
    b.data.vertices.foreach_set('co', [c * .01 for p in V for c in p]); b.data.materials.append(stuff('flint', flint, 0)); b.data.uv_layers or b.data.uv_layers.new(name='UVMap'); b.data.polygons.foreach_set('use_smooth', [True] * len(b.data.polygons)); b.data.update(); tag(b, 'struck', A); b['tris'] = 3600; parts.append(b)
    m = stuff('sinew', sinew, .05); P = [v.co * 100 for v in shaft.data.vertices if .24 < v.co.z < .392]; y0 = (max(p.y for p in P) + min(p.y for p in P)) / 2; A, B_ = max(abs(p.x) for p in P) + .16, (max(p.y for p in P) - min(p.y for p in P)) / 2 + .16
    Q, a, S = [], 0., 14; low, high = 28.15, 38.15
    def go(turns, z): # on round the haft; z(share of the way, angle)
        nonlocal a
        N = int(turns * S); a0 = a
        for i in range(N): a = a0 + 2 * pi * (i + 1) / S; t = (i + 1) / N; k = 1 + .10 * lift_ + .02 * n2(a, 3); Q.append((A * k * cos(a), y0 + B_ * k * sin(a), z(t, a)))
    lift_ = 0; a = -pi / 2; go(5, lambda t, a: 25.4 + 2.75 * t)
    for r_ in range(3): lift_ = .6 + r_ * .5; go(1, lambda t, a: low - .42 * r_ + (high - low + .84 * r_) * (sin(a) + 1) / 2)
    go(.5, lambda t, a: high + .3); go(.5, lambda t, a: high + .3 - (high - low + .6) * t)
    go(.5, lambda t, a: low - .2)
    for r_ in range(3): lift_ = 1.0 + r_ * .5; go(1, lambda t, a: low - .42 * r_ + (high - low + .84 * r_) * (1 - sin(a)) / 2)
    lift_ = 0.; go(3, lambda t, a: high - .1 + 1.0 * t); pipe(Q, .30, m, 7, flat_=1.15)
    pipe(path(Q[-1], Vector(Q[-1]) + Vector((.5, .9, -.7)), Vector(Q[-1]) + Vector((.7, 1.0, -2.0)), Vector(Q[-1]) + Vector((.3, 1.3, -3.3)), n=4), lambda t: .27 * (1 - .5 * t), m, 6)
    tar = stuff('pitch', pitch_, .1); [lump(lambda d, s=s: Vector((d.x * 1.95, y0 + s * (B_ - .55) + d.y * 1.05, zc + d.z * 4.3)) * 1. + d * .30 * noise.noise(d * 3 + off * s), tar, (20, 14)) for s in (-1, 1)]
@good('HandHammer', size=2048)
def f():
    o = middle(found.one('cross_pein_hammer'), (.5, .5, 0)); put(o, (0, 0, 0), (0, 0, pi / 2), 1.45); worn = lambda g, c, r, k, h: (g.mix(g.mul(g.edge(.10), k, .7), c, (.46, .45, .43)), r, k, h)
    low = [v.co for v in o.data.vertices if v.co.z < .30]; rx, ry = max(abs(p.x) for p in low), max(abs(p.y) for p in low); print('WW hammer shaft', rx * 100, ry * 100); o.data.transform(Matrix.Translation((0, 0, -.119))); o.data.materials.clear(); o.data.materials.append(scanned('cross_pein_hammer', worn))

@found.piece('Lantern')
def f(): # a storm lantern, burning: the scan's brass as it is, clear glass, and in it a wick with its flame
    got = scan('Lantern_01', tris=10500); k = 31.4 / 29.4; glow = found.flat('LampGlow', (1., .56, .2), .5, 0., 6.); glass = bpy.data.materials.new('GX_LanternGlass'); glass.use_nodes = True; b = glass.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.70, .72, .66, 1); b.inputs['Roughness'].default_value = .05; b.inputs['Alpha'].default_value = .18; glass.surface_render_method = 'BLENDED'
    for o in got:
        m = o.data.materials[0]; m.name = 'GX_Lantern' if 'glass' not in o.name else 'old'; m.surface_render_method = 'DITHERED'
        if 'glass' in o.name: o.data.materials.clear(); o.data.materials.append(glass)
        put(o, (0, 0, 0), (0, 0, 0), k)
    o = next(o for o in got if 'glass' not in o.name); b = bmesh.new(); b.from_mesh(o.data); u = b.loops.layers.uv.active # the scan's ring has five corners: a round one in its place, of the same brass
    old = [v for v in b.verts if .220 < v.co.z < .2546 and abs(v.co.y) < .0016 and abs(v.co.x) < .0162]; tint = [l[u].uv.copy() for v in old for l in v.link_loops]; tint = tint[len(tint) // 2]; bmesh.ops.delete(b, geom=old, context='VERTS'); b.to_mesh(o.data); b.free()
    r = pipe([(-.60, 0, 21.95), (-.60, 0, 22.3), *[(1.46 * math.sin(a), 0, 23.86 - 1.46 * math.cos(a)) for a in [-.42 - (2 * pi - .84) * i / 23 for i in range(24)]], (.60, 0, 22.3), (.60, 0, 21.95)], .11, o.data.materials[0], 8); [setattr(l, 'uv', tint) for l in r.data.uv_layers.active.data]
    turned((0, 0, 6.4), [(.62, 0), (.62, 1.0), (.42, 1.15)], got[0].data.materials[0] if 'glass' not in got[0].name else got[1].data.materials[0], n=12); lump(lambda d: Vector((d.x * .78 * (1 - .45 * max(0, d.z)), d.y * .42 * (1 - .45 * max(0, d.z)), 9.0 + d.z * (2.5 if d.z > 0 else 1.45))), glow, (14, 12))

if __name__ == '__main__': run()
