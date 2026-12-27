"""Health, food and warmth at the bottom left, made in Blender as three round gauges, with the wolf of Ali's own drawing: python vitals.py <folder for the pictures> <his 09-can-zolagi-qurd.png> [samples]
One unit is one pixel of a 1080 screen; drawn at two for a 4K one. Out: plate (the empty gauges), fill (the light in all of them), wolf, food, heat. vitals_sheet.py makes one sheet of them."""
import bpy, sys, math, cv2, numpy as np
from mathutils import Vector
OUT, ART = sys.argv[1:3]; SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 96
T = 2 * math.pi
art = cv2.imread(ART, cv2.IMREAD_UNCHANGED)[:, :330]; art = art[art.shape[0] // 2:]
Bc, Gc, Rc, Ac = [art[:, :, i].astype(int) for i in range(4)]
def trace(mask, keep, eps=1.5):
    m = cv2.copyMakeBorder(mask.astype(np.uint8) * 255, 40, 40, 40, 40, cv2.BORDER_CONSTANT); m = cv2.GaussianBlur(cv2.resize(m, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC), (0, 0), 3)
    m = (m > 127).astype(np.uint8)
    f, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    return [cv2.approxPolyDP(c, eps * 4, True)[:, 0, :] / 4. - 40 for c in f if cv2.contourArea(c) > keep * 16]
cream = (Ac > 128) & (Rc > 150) & (Gc > 130); cross = (Ac > 128) & (Rc > 150) & (Gc < 90)
FACE = trace(cream | cross, 60); CROSS = trace(cross, 60, 3)
lo, hi = np.vstack(FACE).min(0), np.vstack(FACE).max(0); mid, tall = (lo + hi) / 2, hi[1] - lo[1]
def ring(cx, cy, r, n=160): return [(cx + r * math.cos(T * i / n), cy + r * math.sin(T * i / n)) for i in range(n)]
def arc(cx, cy, r, w, a0=.375 * T, a1=1.125 * T, n=120):  # a bow with round ends, clockwise from the lower left
    f = lambda R, a: (cx + R * math.cos(a), cy + R * math.sin(a)); e = lambda a, s: [(f(r, a)[0] + w * math.cos(a + s * i / 16 * T / 2), f(r, a)[1] + w * math.sin(a + s * i / 16 * T / 2)) for i in range(1, 16)]
    return [f(r + w, a0 + (a1 - a0) * i / n) for i in range(n + 1)] + e(a1, 1) + [f(r - w, a1 - (a1 - a0) * i / n) for i in range(n + 1)] + [(f(r, a0)[0] + w * math.cos(a0 + T / 2 + i / 16 * T / 2), f(r, a0)[1] + w * math.sin(a0 + T / 2 + i / 16 * T / 2)) for i in range(1, 16)]

def begin():
    global S, steel, edge, well, bone, sign, red, eye, cam
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
    S.render.engine = 'CYCLES'; S.cycles.samples = SAMPLES; S.cycles.use_denoising = True; S.render.film_transparent = True; S.view_settings.view_transform = 'Standard'; S.render.image_settings.color_mode = 'RGBA'
    def mat(name, c, metal, rough):
        m = bpy.data.materials.new('MAT_' + name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough; return m
    steel = mat('Steel_Black', (.030, .036, .041), .85, .36); edge = mat('Steel_Edge', (.16, .18, .19), 1, .28); well = mat('Well', (0, 0, 0), 0, .9); q = well.node_tree.nodes['Principled BSDF'].inputs; q['Specular IOR Level'].default_value = 0; q['Emission Color'].default_value = (.0035, .0055, .0070, 1); q['Emission Strength'].default_value = 1
    bone = mat('Steel_Bone', (.60, .55, .47), .55, .42); sign = mat('Steel_Sign', (.42, .45, .45), .6, .4); red = mat('Red', (.70, .03, .018), .1, .35)
    w = bpy.data.worlds.new('W'); S.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links
    co, sp, ra, mr = [n.new('ShaderNode' + k) for k in ('TexCoord', 'SeparateXYZ', 'ValToRGB', 'MapRange')]; mr.inputs[1].default_value = -1
    l.new(co.outputs['Generated'], sp.inputs[0]); l.new(sp.outputs['Y'], mr.inputs[0]); l.new(mr.outputs[0], ra.inputs[0]); l.new(ra.outputs[0], n['Background'].inputs[0])
    e = ra.color_ramp.elements; e[0].position = .25; e[0].color = (.04, .05, .06, 1); e[1].position = .9; e[1].color = (.95, 1, 1.05, 1); n['Background'].inputs[1].default_value = .9
    for at, en, size, c in (((40, 200, 230), 1.1e6, 140, (1, .97, .92)), ((520, -330, 200), 2.2e5, 160, (.75, .88, 1))):
        d = bpy.data.lights.new('L', 'AREA'); d.energy = en; d.size = size; d.color = c; o = bpy.data.objects.new('L', d); o.location = at; S.collection.objects.link(o); o.rotation_euler = (Vector((237, -61, 0)) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    cam = bpy.data.cameras.new('CAM'); cam.type = 'ORTHO'; cam.clip_end = 2000; eye = bpy.data.objects.new('CAM', cam); S.collection.objects.link(eye); S.camera = eye
def lit(y0, y1):  # light in a tube, grey: the game gives it its colour
    m = bpy.data.materials.new('MAT_Fill'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']
    p, s, g, c = [n.new('ShaderNode' + k) for k in ('NewGeometry', 'SeparateXYZ', 'MapRange', 'ValToRGB')]; g.inputs[1].default_value = -y0; g.inputs[2].default_value = -y1
    l.new(p.outputs['Position'], s.inputs[0]); l.new(s.outputs['Y'], g.inputs[0]); l.new(g.outputs[0], c.inputs[0]); l.new(c.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .95
    b.inputs['Base Color'].default_value = (.12, .12, .12, 1); b.inputs['Roughness'].default_value = .3; e = c.color_ramp.elements; e[0].color = (.86,) * 3 + (1,); e[1].color = (.36,) * 3 + (1,); k = e.new(.45); k.color = (.72,) * 3 + (1,)
    return m
def form(shapes, low, high, m, name, bevel=.8, res=3):  # flat outline with holes, thickness and an even rounded edge
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = max(.01, (high - low) / 2 - bevel); c.bevel_depth = bevel; c.offset = -bevel; c.bevel_resolution = res
    for pts in shapes:
        s = c.splines.new('POLY'); s.points.add(len(pts) - 1); s.use_cyclic_u = True
        for q, p in zip(s.points, pts): q.co = (p[0], -p[1], 0, 1)
    c.materials.append(m); o = bpy.data.objects.new('SM_' + name, c); o.location.z = (low + high) / 2; S.collection.objects.link(o); return o
def wolf(cx, cy, high, z):
    k = high / tall; at = lambda ss: [[((p[0] - mid[0]) * k + cx, (p[1] - mid[1]) * k + cy) for p in s] for s in ss]
    return [form(at(FACE), z + 1.6, z + 4, bone, 'WolfFace', .55), form(at(CROSS), z + 3.4, z + 5, red, 'WolfCross', .3)]
def turned(p, a): return [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in p]
def meal(cx, cy, k, z=0):
    a = -2.35 + math.pi; ps = [[(6.9 * math.cos(t) * (1 - .22 * math.sin(t)), 8.2 * math.sin(t) - 3.4) for t in np.linspace(0, T, 60, endpoint=False)], [(-1.6, 3), (1.6, 3), (1.6, 10), (-1.6, 10)], ring(-1.8, 10.6, 2.3, 30), ring(1.8, 10.6, 2.3, 30)]
    return [form([[(cx + k * x, cy + k * y) for x, y in turned(p, a)]], z, z + 2.4 + .15 * i, sign, 'Leg', .3) for i, p in enumerate(ps)]
def therm(cx, cy, k, z=0):
    stem = [(-3.2, 2)] + [(3.2 * -math.cos(t), -7 - 3.2 * math.sin(t)) for t in np.linspace(0, math.pi, 16)] + [(3.2, 2)]
    ps = [stem, ring(0, 5.4, 5.4, 60)] + [[(5.2, y), (9, y), (9, y + 1.8), (5.2, y + 1.8)] for y in (-9, -5, -1)]
    return [form([[(cx - 2 + k * x, cy + k * y) for x, y in p]], z, z + 2.4 + .15 * i, sign, 'Therm', .3) for i, p in enumerate(ps)]
def shoot(name, show, box, hold=()):
    x0, y0, x1, y1 = box
    for o in S.objects:
        if o.type == 'CURVE': o.hide_render = o not in show and o not in hold; o.is_holdout = o in hold
    cam.ortho_scale = max(x1 - x0, y1 - y0); eye.location = ((x0 + x1) / 2, -(y0 + y1) / 2, 500); S.render.resolution_x, S.render.resolution_y = int(2 * (x1 - x0)), int(2 * (y1 - y0)); S.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True)
BOX = (-6, -6, 340, 130)

begin(); base, fill = [], []
for cx, cy, R, r, w in ((62, 60, 60, 50, 5), (182, 74, 46, 38, 4), (286, 74, 46, 38, 4)):  # middle, outer edge, middle of the groove, half its width; GenesisHUD.cpp has the same
    a = arc(cx, cy, r, w); base += [form([ring(cx, cy, R), a], -8, 0, steel, 'Dial', 1.4, 5), form([ring(cx, cy, R - 2)], -8, -5, well, 'Floor', .1), form([arc(cx, cy, r - w - 3.2, .6)], -1, .5, edge, 'Line', .25)]
    fill.append(form([arc(cx, cy, r, w - .8)], -5, -.6, lit(cy - R, cy + R), 'Fill', 1.8, 6))
shoot('plate', base, BOX); shoot('fill', fill, BOX)
shoot('wolf', wolf(62, 54, 58, 0), (28, 21, 96, 87)); shoot('food', meal(182, 68, 1.35), (162, 48, 202, 88)); shoot('heat', therm(286, 69, 1.35), (266, 49, 306, 89))
