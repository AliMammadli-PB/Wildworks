"""The parachutes, made the way a round emergency parachute is sewn: gores cut on the bias from five panels, tapes over every seam,
a hem, an open vent with its lines, two drive slots, a line from every seam to one of four risers, and the risers on the harness. Own work."""
import math
import numpy as np
import bpy
from person import D, unit, sheet, metal, cloth_look
from friends import cord
SHADES = {'blue': ((.050, .085, .150), (.120, .180, .270)), 'rust': ((.330, .092, .028), (.480, .230, .110)), 'olive': ((.082, .118, .048), (.170, .200, .095))}
PANELS = np.array([0, .20, .40, .60, .80, 1.])   # where the cross seams lie, from the vent to the hem

def nylon(name):
    """Thin ripstop: lit from both sides, darker where the seams double it, with creases that run from the vent to the hem."""
    m = D.materials.new(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; N.clear()
    def nd(k, **v): n = N.new('ShaderNode' + k); [setattr(n, a, x) for a, x in v.items()]; return n
    def op(k, a, b=None, c=None):
        n = nd('Math', operation=k)
        for i, x in enumerate((a, b, c)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L(x, n.inputs[i])
        return n.outputs[0]
    uv = nd('Attribute', attribute_name='gore'); s = nd('SeparateXYZ'); L(uv.outputs['Vector'], s.inputs[0]); across, along, own = s.outputs; tint = nd('Attribute', attribute_name='tint'); half = op('SUBTRACT', .5, op('ABSOLUTE', op('SUBTRACT', across, .5)))   # 0 on a seam
    gauss = lambda d, w: op('EXPONENT', op('MULTIPLY', op('POWER', op('DIVIDE', d, w), 2.), -1.))
    wide = nd('Attribute', attribute_name='width').outputs['Fac']; edge = op('MULTIPLY', half, wide); radial = op('LESS_THAN', edge, .017); cross = nd('Attribute', attribute_name='cross').outputs['Fac']; flat = op('LESS_THAN', cross, .011); hem = nd('Attribute', attribute_name='hem').outputs['Fac']; band = op('LESS_THAN', hem, .045)
    sewn = op('MAXIMUM', op('MAXIMUM', radial, op('MULTIPLY', flat, .75)), band); stitch = op('MULTIPLY', op('MAXIMUM', gauss(op('SUBTRACT', edge, .012), .0016), gauss(op('SUBTRACT', cross, .007), .0014)), op('GREATER_THAN', op('SINE', op('MULTIPLY', along, 900.)), -.3))
    # creases: noise drawn out along the gore, strongest where a line pulls at the hem
    place = nd('CombineXYZ'); L(op('MULTIPLY_ADD', across, wide, op('MULTIPLY', own, 7.3)), place.inputs[0]); L(op('MULTIPLY', along, .16), place.inputs[1]); L(own, place.inputs[2])
    fine = nd('TexNoise'); fine.inputs['Scale'].default_value = 9; fine.inputs['Detail'].default_value = 6; fine.inputs['Roughness'].default_value = .58; fine.inputs['Distortion'].default_value = .7; L(place.outputs[0], fine.inputs['Vector'])
    pl = nd('CombineXYZ'); L(op('MULTIPLY', across, wide), pl.inputs[0]); L(along, pl.inputs[1]); L(own, pl.inputs[2]); dirt = nd('TexNoise'); dirt.inputs['Scale'].default_value = 2.2; dirt.inputs['Detail'].default_value = 9; dirt.inputs['Roughness'].default_value = .66; L(pl.outputs[0], dirt.inputs['Vector'])
    puck = nd('TexWave', wave_type='BANDS', bands_direction='Y'); puck.inputs['Scale'].default_value = 6.; puck.inputs['Distortion'].default_value = 5.; L(pl.outputs[0], puck.inputs['Vector']); pucker = op('MULTIPLY', puck.outputs[0], op('MAXIMUM', gauss(edge, .055), gauss(cross, .035)))
    grid = op('MAXIMUM', op('GREATER_THAN', op('SINE', op('MULTIPLY', op('MULTIPLY', across, wide), 2 * math.pi / .012)), .93), op('GREATER_THAN', op('SINE', op('MULTIPLY', along, 2 * math.pi / .012)), .93))
    h = op('ADD', op('ADD', op('MULTIPLY', fine.outputs[0], 1.), op('MULTIPLY', pucker, .20)), op('ADD', op('MULTIPLY', sewn, .10), op('MULTIPLY', grid, .006))); bump = nd('Bump'); bump.inputs['Strength'].default_value = .85; bump.inputs['Distance'].default_value = .060; L(h, bump.inputs['Height'])
    mr = nd('MapRange'); mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = .30, .72, .86, 1.42; L(dirt.outputs[0], mr.inputs[0]); front = nd('VectorMath', operation='SCALE'); L(tint.outputs['Vector'], front.inputs[0]); L(op('MULTIPLY', mr.outputs[0], op('SUBTRACT', 1., op('MULTIPLY', stitch, .25))), front.inputs[3])
    back = nd('VectorMath', operation='SCALE'); L(front.outputs[0], back.inputs[0]); L(op('SUBTRACT', 1.15, op('MULTIPLY', sewn, .72)), back.inputs[3])   # two or three layers let less through
    a, b, x, g, y, q = nd('BsdfDiffuse'), nd('BsdfTranslucent'), nd('MixShader'), nd('BsdfGlossy'), nd('MixShader'), nd('OutputMaterial'); a.inputs['Roughness'].default_value = .6; L(front.outputs[0], a.inputs[0]); L(back.outputs[0], b.inputs[0]); g.inputs['Roughness'].default_value = .55; g.inputs[0].default_value = (.8, .8, .8, 1); x.inputs[0].default_value = .48; y.inputs[0].default_value = .015
    for n in (a, b, g): L(bump.outputs[0], n.inputs['Normal'])
    L(a.outputs[0], x.inputs[1]); L(b.outputs[0], x.inputs[2]); L(x.outputs[0], y.inputs[1]); L(g.outputs[0], y.inputs[2]); L(y.outputs[0], q.inputs[0]); return m

def profile(r, n):
    """The line of a full canopy from the vent to the hem: radius and height, evenly spaced along the cloth."""
    f = np.linspace(.07, 1.80, 400); R = r * np.sin(np.minimum(f, 1.5708)) ** .94 * (1 - .10 * (np.maximum(0, f - 1.42) / .38) ** 1.6); z = np.where(f < 1.5708, r * .80 * (np.cos(f) - 1), -.80 * r - (f - 1.5708) * r * .78); l = np.r_[0, np.cumsum(np.hypot(np.diff(R), np.diff(z)))]; t = np.linspace(0, l[-1], n); return np.interp(t, l, R), np.interp(t, l, z), t

def canopy(top, r, shade, hang, lamp_rgb=(1, .9, .75), watt=0, gores=24, seed=1, tilt=(0, 0), via=None, slots=False):
    """`hang`: the middle between the shoulders. `via`: two points (right, left) the front risers pass through, a jumper's hands."""
    rng = np.random.default_rng(seed); top, hang = np.array(top, float), np.array(hang, float); A, B_ = 14, 75; R, Z, S_ = profile(r, B_ + 1); s = S_ / S_[-1]; main, pale = (np.array(c) for c in SHADES[shade]); u = np.linspace(0, 1, A + 1); V_, F, gv, tint, wide, cross, hem = [], [], [], [], [], [], []
    seam_z = rng.normal(0, .010, gores) * r; seam_r = 1 + rng.normal(0, .010, gores); fat = 1 + rng.normal(0, .22, gores); w_ = 2 * np.pi / gores; tl = np.tan(np.radians(tilt)); seam = []
    ease = u * u * (3 - 2 * u)
    for g in range(gores):
        h = (g + 1) % gores; an = (g + u) * w_; base = (seam_r[g] * (1 - ease) + seam_r[h] * ease); lift = seam_z[g] * (1 - ease) + seam_z[h] * ease; bow = np.sin(np.pi * u) ** .72; ph = rng.random(4) * 6.28; k0 = len(V_)
        for j in range(B_ + 1):
            wd = max(R[j] * w_, .02); sv = s[j] + (abs(u - .5) - .25) * wd * .60 / S_[-1] * min(1, 9 * s[j] * (1 - s[j]) ** .7); Rj, Zj = np.interp(sv, s, R), np.interp(sv, s, Z)   # the rows run in chevrons, as the panels are cut
            swell = .27 * fat[g] * wd * (.35 + .65 * s[j]); cr = sum(a_ * np.sin(u * f_ * 2 * np.pi + p + s[j] * q) for a_, f_, p, q in ((.012, 1.5, ph[0], 3.), (.008, 3, ph[1], -4.), (.005, 5, ph[2], 5.))) * bow * (.25 + 1.6 * s[j] ** 5 + 1.1 * np.exp(-(s[j] / .08) ** 2))
            rr = Rj * (1 + (base - 1) * s[j]) * np.cos(w_ / 2) / np.cos((u - .5) * w_) + (swell * bow + cr * r * .28) * min(1, .35 + s[j]); up = Zj + lift * s[j] ** 2 + swell * bow * .55 * max(0, 1 - s[j] * 1.6) + bow * .050 * r * s[j] ** 9
            x, y = np.cos(an) * rr, np.sin(an) * rr; V_ += np.c_[x, y, up + x * tl[0] + y * tl[1]].tolist(); gv += np.c_[u, sv * S_[-1], np.full(A + 1, g + .5)].tolist(); wide += [wd] * (A + 1); cross += [min(abs(s[j] - p) for p in PANELS[1:-1]) * S_[-1]] * (A + 1); hem += [min(S_[-1] - S_[j], S_[j])] * (A + 1)
        shade_ = 1 + rng.normal(0, .07, 5); faded = 1 + rng.normal(0, .05); hole = slots and g in (gores // 4 - 2, gores // 4 + 1)
        for j in range(B_):
            for i in range(A):
                k = min(4, j * 5 // B_)
                if hole and k == 3: continue
                o = k0 + j * (A + 1) + i; F.append((o, o + 1, o + A + 2, o + A + 1)); tint.append((pale if k == 0 else main * 1.) * shade_[k] * faded)
        seam.append(np.array([V_[k0 + j * (A + 1)] for j in range(B_ + 1)]))
    me = D.meshes.new('Canopy'); me.from_pydata((np.array(V_) + top).tolist(), [], F); me.shade_smooth()
    for n, v, kind in (('gore', gv, 'FLOAT_VECTOR'),): me.attributes.new(n, kind, 'POINT').data.foreach_set('vector', np.array(v, 'f').ravel())
    for n, v in (('width', wide), ('cross', cross), ('hem', hem)): me.attributes.new(n, 'FLOAT', 'POINT').data.foreach_set('value', np.array(v, 'f'))
    me.attributes.new('tint', 'FLOAT_VECTOR', 'FACE').data.foreach_set('vector', np.array(tint, 'f').ravel()); me.materials.append(nylon('Nylon')); o = D.objects.new('Canopy', me); bpy.context.scene.collection.objects.link(o)
    line = metal('LineCord', (.40, .38, .33), .75); line.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0; steel = metal('Link', (.55, .55, .54), .30); web = cloth_look('RiserWeb', 'hessian_230', (.085, .080, .060), .05, 1.2, .3)
    ends = {(a, b): hang + np.array([.19 * a, .13 * b + .02, .98]) for a in (-1, 1) for b in (-1, 1)}; count = {k: 0 for k in ends}
    for g in range(gores):
        p = seam[g] + top; cord('Tape', p[::3] + unit(p[::3] - (top - [0, 0, .5 * r])) * .003, .0050, line)   # the line runs on over the cloth, up to the vent
        an = g * w_; k = (1 if math.cos(an + .01) > 0 else -1, 1 if math.sin(an + .01) > 0 else -1); e = ends[k] + np.array([(count[k] - 2.5) * .011, 0, .035]); count[k] += 1; q = p[-1]; t = np.linspace(0, 1, 18)[:, None]; sag = np.c_[np.zeros(18), np.zeros(18), np.sin(t[:, 0] * np.pi)] * -.012 * r * rng.uniform(.3, 1.4); cord('Line', q + (e - q) * t + sag, .0032, line)
        if g < gores // 2: cord('VentLine', np.array([seam[g][0] + top, seam[g + gores // 2][0] + top]), .0035, line)
    for (a, b), e in ends.items():
        c = [e + [i, 0, j] for i, j in ((-.034, .035), (.034, .035), (.026, -.012), (-.026, -.012), (-.034, .035))]; [cord('Link', np.array([c[i], c[i + 1]]), .0045, steel) for i in range(4)]
        foot = hang + np.array([.095 * a, .055 * b + .02, -.02]); way = [e - [0, 0, .010], e * .5 + foot * .5, foot] if via is None or b > 0 else [e - [0, 0, .010], np.array(via[0 if a < 0 else 1], float), foot]; d = np.r_[0, np.cumsum([np.linalg.norm(way[i + 1] - way[i]) for i in range(2)])]; v = np.linspace(0, d[-1], 26); p = np.stack([np.interp(v, d, [w[i] for w in way]) for i in range(3)], 1)
        for _ in range(3): p[1:-1] = (p[:-2] + p[2:] + 2 * p[1:-1]) / 4
        sheet('Riser', [p + np.array([1, 0, 0]) * .0215 * k for k in (-1, -.5, 0, .5, 1)], web, .0028, 1, False)
    bpy.ops.mesh.primitive_circle_add(vertices=24, radius=R[0] * 1.45, fill_type='NGON', location=(top + [0, 0, .05]).tolist()); lid = bpy.context.object; lid.name = 'VentShade'; lid.visible_camera = lid.visible_glossy = False; dark = D.materials.new('VentShade'); dark.use_nodes = True; dark.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0, 0, 0, 1); lid.data.materials.append(dark)   # else the moon draws a bright disc on the cloth below
    if watt: l = D.lights.new('ChuteLamp', 'POINT'); l.energy = watt; l.color = lamp_rgb; l.shadow_soft_size = .05; k = D.objects.new('ChuteLamp', l); bpy.context.scene.collection.objects.link(k); k.location = top - [0, 0, .75 * r + .7]
    return o
