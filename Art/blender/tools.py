"""What the hand holds: a true stone axe and a smith's hammer, in place of the steel hatchet and the science fiction one.
  blender -b -P Art/blender/tools.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb and Icon_<Name>.png, as found.py does.
The hand knows a tool by its shaft: StoneAxe keeps the shaft of wooden_axe_03 point for point (drawn with the butt at z -22.4, moved to 0 on the way out) and its edge 12.3 out to -Y;
HandHammer has its butt at z -11.9 and a shaft of 1.8 radius, as TrailHammer. Run Tools/tool_sockets.py on them afterwards.
Lantern stands where the camp kit's stood, as tall as that. Shafts and the hammer's head: Poly Haven (CC0); the rest is ours."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from goods import *
import goods
pieces.clear()

def scanned(name, wear=None): # the scan's own pictures as a recipe
    d = SRC / name / 'textures'; f = lambda k: next(p for p in d.iterdir() if k in p.name)
    def make(g):
        im = picture(f('diff')); c = g.pic(im).outputs[0]; s = g.new('SeparateColor'); g.put(s.inputs[0], g.pic(picture(f('arm'), data=True)).outputs[0]); h = g.mul(g.grey(c), .05); r, k = s.outputs[1], s.outputs[2]
        return wear(g, c, r, k, h) if wear else (c, r, k, h)
    return stuff(name, make, .06)
def loose(o): # the bodies a scan is made of
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT'); return list(bpy.context.selected_objects)

def greenstone(g): # knapped, then ground at the edge: scars like shells over the body, polish and scratches toward the bit
    x, y, z = g.xyz; a = g.fog(3.2, 7, .62, .5); f = g.fog(.35, 5, .6); sc_ = g.cells(2.1, warp=.45, stretch=(.8, 1.2, 1)); sm = g.cells(.95, warp=.5); bit = g.ramp(y, -7.6, -10.6); ridge = g.ramp(g.cells(2.1, 'DISTANCE_TO_EDGE', .45, (.8, 1.2, 1)), .07, .0)
    vein = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(g.fog(3.6, 5, .6, 1.2, 5.), .5)), .014, .002), g.ramp(g.fog(4, 2, off=17.), .54, .66), .5); c = g.mix(a, (.026, .031, .028), (.078, .088, .078)); c = g.mix(g.mul(g.ramp(g.fog(1.2, 6, .7, off=9.), .52, .70), .35), c, (.125, .130, .112)); c = g.mix(g.mul(g.ramp(g.fog(.22, 3, off=30.), .60, .72), .5), c, (.19, .195, .17)); c = g.mix(vein, c, (.27, .28, .25)); c = g.mix(g.mul(ridge, g.sub(1, bit), g.ramp(g.fog(1.3, 5, off=11.), .45, .65), .35), c, (.15, .16, .145)); scratch = g.fog(.5, 4, .6, off=3., stretch=(1, 14, 1)); c = g.mix(g.mul(bit, .30), c, (.12, .13, .118)); e = g.mul(g.edge(.12), .45); c = g.mix(e, c, (.24, .25, .23))
    scar = g.add(g.mul(g.mul(sc_, sc_), .30), g.mul(g.mul(sm, sm), .07)); wood_ = g.mul(g.ramp(y, -9.4, -11.6), g.ramp(g.fog(1.1, 6, .7, off=21.), .45, .62), .5); c = g.mix(wood_, c, (.17, .10, .05)); return c, g.mix(bit, g.ramp(f, .3, .7, .52, .74), g.ramp(scratch, .3, .7, .24, .46)), 0., g.add(g.mix(bit, scar, g.mul(scratch, .010)), g.mul(f, .012))
def sinew(g): # strips of rawhide, wetted, wound and dried hard
    a, f = g.fog(1.6, 6, .65), g.fog(.12, 4); c = g.mix(a, (.13, .070, .032), (.36, .235, .125)); d = g.sub(1, g.ramp(g.hollow(.5), .2, .85)); c = g.mix(g.mul(d, .85), c, (.045, .024, .013)); return c, g.ramp(a, .3, .7, .42, .66), 0., g.add(g.mul(f, .02), g.mul(a, .03))
def pitch_(g): a = g.fog(.9, 6, .65); return g.mix(a, (.010, .007, .005), (.040, .024, .014)), g.ramp(a, .35, .65, .22, .60), 0., g.mul(a, .16)
@good('StoneAxe', size=2048, at=(.041, 4.346, 22.376)) # the zero of wooden_axe_03 as the game imported it, at the foot of its box: the hands (GenesisPose, HoldOf) are set by that
def f():
    o = scan('wooden_axe_03')[0]; got = sorted(loose(o), key=lambda q: -(max(v.co.z for v in q.data.vertices) - min(v.co.z for v in q.data.vertices))); shaft = got[0]; [bpy.data.objects.remove(q) for q in got[1:]]
    dark = lambda g, c, r, k, h: (g.mix(g.mul(g.sub(1, g.ramp(g.hollow(1.4), .25, .9)), .8), c, (.03, .018, .011)), g.top(r, .42), 0., h)
    shaft.data.materials.clear(); shaft.data.materials.append(scanned('wooden_axe_03', dark)); shaft.data.name = 'shaft'; parts.append(shaft)
    # the blade: a lens in section, narrow through the haft, wide and curved at the bit. y runs from the poll to the bit
    ny, n = 34, 28; V = []; zc = 33.2; off = Vector((4, 9, 2))
    for i in range(ny + 1):
        t = i / ny; y = 4.7 - 16.9 * t; up = (3.0 + .7 * min(1, t * 6) ** .5 + 2.7 * max(0, t - .34) ** 1.35 * 1.55) * (.80 + .20 * min(1, t / .07) ** .5); dn = (3.0 + .7 * min(1, t * 6) ** .5 + 4.2 * max(0, t - .34) ** 1.35 * 1.55) * (.80 + .20 * min(1, t / .07) ** .5); th = 1.62 * min(1, (t + .02) / .10) ** .45 * (1 if t < .55 else max(.012, 1 - ((t - .55) / .45) ** 1.9))
        for j in range(n):
            a = 2 * pi * j / n; c, s = cos(a), sin(a); h = up if s > 0 else dn; sag = .75 * (1 - s * s) * max(0, t - .8) / .2 # the bit is a bow
            p = Vector((math.copysign(abs(c) ** 1.12, c) * th, y + (1.5 * s * s) * max(0, (t - .62) / .38) ** 2 , zc + math.copysign(abs(s) ** .92, s) * h)); d = Vector((c, 0, s * .5)); q = p * .42 + off; k = min(1, 5 * (1 - t) + .05); p += d * (.34 * noise.noise(q) + .16 * noise.noise(q * 2.4)) * k * (.5 if abs(y) < 3.2 else 1) + Vector((0, .10 * noise.noise(Vector((s * 6, 3, t * 3))) * (t > .9), 0)); V.append(p)
    F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(ny) for j in range(n)] + [tuple(range(n)), tuple(range(ny * n, ny * n + n))[::-1]]; b = quads(V, F, stuff('greenstone', greenstone, .05), True, .9); bpy.context.view_layer.objects.active = b; bpy.ops.object.select_all(action='DESELECT'); b.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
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
    turned((0, 0, 6.4), [(.62, 0), (.62, 1.0), (.42, 1.15)], got[0].data.materials[0] if 'glass' not in got[0].name else got[1].data.materials[0], n=12); lump(lambda d: Vector((d.x * .78 * (1 - .45 * max(0, d.z)), d.y * .42 * (1 - .45 * max(0, d.z)), 9.0 + d.z * (2.5 if d.z > 0 else 1.45))), glow, (14, 12))

if __name__ == '__main__': run()
