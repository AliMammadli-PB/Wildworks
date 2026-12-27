"""Painted and bare steel, plastic and rubber that have been at work, baked with all that lies on them (worn edges, dirt in corners, runs under
bolts, dust on top) into ONE set of pictures for a whole model: one surface is one draw call in the game. Centimetres, X forward, Z up.
A model is built of `one` (made once, unwrapped, baked) and its copies, which show the same piece of picture. After Tools/fetch_polyhaven.py."""
import bpy, bmesh, math, os, random
import numpy as np
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import glow as shine_
from math import pi, sin, cos
from pathlib import Path
from mathutils import Vector, Matrix, Euler
ROOT = Path(__file__).resolve().parents[2]; SRC = ROOT / 'Art/polyhaven'; QUICK = bool(os.environ.get('WW_QUICK'))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.use_denoising = False
try:
    cards = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP'):
        cards.compute_device_type = kind; cards.get_devices()
        if any(d.type == kind for d in cards.devices): sc.cycles.device = 'GPU'; [setattr(d, 'use', d.type == kind) for d in cards.devices]; break
except (KeyError, TypeError): pass

# ---- what things are made of. paint, what is under it, how worn, how dirty, roughness, metal
KIND = dict(
    paint=dict(c=(.135, .160, .172), worn=1.12, dirt=1., r=(.38, .62)), blue=dict(c=(.030, .085, .140), worn=1.05, dirt=.7, r=(.36, .6)), green=dict(c=(.050, .105, .075), worn=1.05, dirt=.75, r=(.38, .62)),
    yellow=dict(c=(.50, .25, .016), worn=1.25, dirt=.8, r=(.38, .62)), jar=dict(c=(.44, .45, .40), worn=0, dirt=.95, r=(.26, .42), oil=0., acid=1), jarsulfur=dict(c=(.46, .36, .11), worn=0, dirt=.95, r=(.26, .42), oil=0., acid=1), yellowsheet=dict(c=(.50, .25, .016), worn=1.25, dirt=.8, r=(.38, .62), sheet=1), rubble=dict(c=(.115, .098, .084), rock=1, worn=0, dirt=.35, r=(.82, .97), oil=0.), red=dict(c=(.30, .028, .016), worn=1.05, dirt=.7, r=(.36, .6)), white=dict(c=(.45, .435, .385), worn=1., dirt=1.05, r=(.35, .6)), dark=dict(c=(.030, .033, .036), worn=.95, dirt=.8, r=(.42, .68)),
    zinc=dict(c=(.42, .435, .44), worn=0, dirt=.5, r=(.32, .52), metal=.92, spangle=.5), steel=dict(c=(.50, .49, .47), worn=0, dirt=.35, r=(.20, .38), metal=.95), cast=dict(c=(.105, .10, .095), worn=.15, dirt=.6, r=(.5, .75), metal=.6),
    black=dict(c=(.018, .018, .019), worn=0, dirt=.45, r=(.45, .65)), strip=dict(c=(.30, .33, .27), worn=0, dirt=.7, r=(.35, .5)), rubedge=dict(c=(.115, .110, .100), worn=0, dirt=.5, r=(.75, .9)), rubber=dict(c=(.020, .020, .020), worn=0, dirt=.6, r=(.7, .88)), ink=dict(c=(.012, .012, .013), worn=.2, dirt=.3, r=(.4, .6)), sign2=dict(c=(.56, .185, .015), worn=1.05, dirt=.8, r=(.3, .5)), sign=dict(c=(.62, .36, .012), worn=.3, dirt=.45, r=(.35, .5)), alu=dict(c=(.56, .565, .57), worn=0, dirt=.4, r=(.30, .46), metal=.95), brick=dict(c=(.24, .13, .085), worn=0, dirt=.9, r=(.85, .95)), brick2=dict(c=(.155, .080, .055), worn=0, dirt=1.1, r=(.85, .95)), brick3=dict(c=(.040, .031, .027), worn=0, dirt=.8, r=(.88, .96)), concrete=dict(c=(.30, .29, .27), worn=0, dirt=.95, r=(.82, .95), oil=.38, seep=.10),
    blue2=dict(c=(.10, .125, .14), worn=1.45, dirt=1.25, r=(.45, .7)), yellow2=dict(c=(.46, .235, .018), worn=1.42, dirt=1.15, r=(.42, .68)), zinc2=dict(c=(.33, .34, .335), worn=.78, dirt=.95, r=(.42, .66), metal=.8, spangle=.5), wood3=dict(c=(.235, .185, .135), worn=0, dirt=.6, r=(.75, .95)), grease=dict(c=(.014, .011, .008), worn=0, dirt=.1, r=(.16, .34)),
    weld=dict(c=(.21, .185, .16), worn=0, dirt=.35, r=(.32, .55), metal=.75), bright=dict(c=(.62, .63, .64), worn=0, dirt=.08, r=(.18, .30), metal=.95), tool=dict(c=(.13, .135, .145), worn=0, dirt=.35, r=(.16, .34), metal=.95),
    hot=dict(c=(.17, .125, .10), worn=.35, dirt=.8, r=(.55, .8), metal=.5), lid=dict(c=(.20, .15, .118), worn=.35, dirt=.45, r=(.55, .8), metal=.35, oil=0., soot=((0, 0, .80), (-.54, 0, .60))), crown=dict(c=(.24, .13, .085), worn=0, dirt=.9, r=(.85, .95), soot=((0, .17, .30), (-.147, -.085, .30), (.147, -.085, .30))), gland=dict(c=(.55, .25, .13), worn=0, dirt=.4, r=(.25, .45), metal=.95, soot=((0, .17, .30), (-.147, -.085, .30), (.147, -.085, .30))), coal=dict(c=(.022, .022, .024), worn=0, dirt=.2, r=(.35, .8)), coal2=dict(c=(.022, .022, .024), worn=0, dirt=.2, r=(.35, .8), black=(1.76, 1.93)), hazard=dict(c=(.54, .29, .015), worn=1.2, dirt=.85, r=(.38, .62)), hazard2=dict(c=(.022, .022, .023), worn=1.2, dirt=.85, r=(.38, .62)), copper=dict(c=(.55, .25, .13), worn=0, dirt=.4, r=(.25, .45), metal=.95),
    bark=dict(c=(.135, .095, .068), grain=1., worn=0, dirt=.9, r=(.85, .98)), wood=dict(c=(.42, .27, .14), worn=0, dirt=.45, r=(.6, .85)), wood2=dict(c=(.29, .165, .080), worn=0, dirt=.5, r=(.65, .9)), leaf=dict(c=(.034, .075, .026), worn=0, dirt=.25, r=(.6, .85)), leaf2=dict(c=(.085, .115, .030), worn=0, dirt=.2, r=(.6, .85)), soil=dict(c=(.040, .027, .018), worn=0, dirt=.3, r=(.9, .98)))
# ---- how it looks today: smooth coats in clear colours, no rust, hardly any dirt. WW_LOOK=old: the worn works of before
LOOK = os.environ.get('WW_LOOK', 'real'); NEW = LOOK != 'old'   # old, new, or real: photographs of real surfaces, see skin.py
if NEW:
    for name, c in dict(paint=(.50, .52, .53), white=(.66, .67, .67), dark=(.038, .042, .048), blue=(.016, .125, .34), blue2=(.50, .52, .53), green=(.022, .20, .115), red=(.52, .030, .016), yellow=(.52, .25, .022), yellow2=(.52, .25, .022), yellowsheet=(.70, .33, .010), sign2=(.78, .19, .010), sign=(.78, .44, .010), hazard=(.72, .37, .010), hazard2=(.020, .021, .023), cast=(.060, .065, .072), concrete=(.42, .42, .41), strip=(.55, .57, .56),
                        zinc=(.56, .57, .58), zinc2=(.44, .45, .46), hot=(.105, .102, .10), lid=(.13, .125, .12), jar=(.60, .61, .58), weld=(.34, .34, .34)).items(): KIND[name]['c'] = c
    for name, k in KIND.items(): k.update(worn=.10 if k.get('worn') else 0, dirt=k.get('dirt', .5) * (.5 if name in ('bark', 'wood', 'wood2', 'wood3', 'leaf', 'leaf2', 'soil', 'coal', 'coal2', 'rubble', 'brick', 'crown', 'lid') else .8), oil=0., spangle=0.)
    for name in ('paint', 'white', 'dark', 'blue', 'blue2', 'green', 'red', 'yellow', 'yellow2', 'yellowsheet', 'sign2', 'sign', 'hazard', 'hazard2'): KIND[name]['r'] = (.34, .42)   # powder coat: satin and even
    for name, q in dict(zinc=(.30, .38), zinc2=(.34, .42), alu=(.28, .32), steel=(.24, .28), bright=(.19, .22), cast=(.42, .52)).items(): KIND[name]['r'] = q; KIND[name]['dirt'] = .22
    KIND['yellow']['worn'] = .30; KIND['paint2'] = dict(KIND['paint'], c=(.455, .475, .485), r=(.44, .52)); KIND['tint'] = dict(c=(.30, .25, .205), worn=0, dirt=.05, r=(.28, .34), metal=.92, oil=0.)   # a cover from another batch, less gloss; steel that heat has browned
# ---- the real ones. colour, grain that the game lays over it, metal, roughness from..to, which photograph spreads the roughness, how often it is chipped, how dirty
def _r(c, grain, metal, r, by, worn=0., dirt=.5, tone=.03): return dict(c=c, grain=grain, metal=metal, r=r, by=by, worn=worn, dirt=dirt, tone=tone)
_p = lambda c, worn=1., r=(.34, .46): _r(c, 'paint', 0., r, 'smooth', worn, .7)
_m = lambda c, r, grain='paint', worn=.5, metal=.6: _r(c, grain, metal, r, 'smooth', worn, .7, .015) | dict(coat=1)   # paint with metal in it: dirt lies on it as on paint
# three darks, told apart by gloss as much as by tone: black metallic on the house, gunmetal on tank, panel and frames, flat black on what carries them
REAL = dict(paint=_m((.0425, .0425, .043), (.30, .34)), paint2=_m((.0475, .0475, .048), (.36, .41)), paint3=_m((.0375, .0375, .038), (.25, .30)), white=_m((.170, .176, .186), (.40, .45)), gloss=_m((.112, .117, .125), (.24, .28)), panel=_m((.079, .0788, .079), (.34, .39), 'brushed'), figure=_p((.60, .61, .62), .02, (.38, .46)), dark=_p((.0195, .0195, .0195), .8, (.62, .72)), blue=_m((.058, .060, .065), (.24, .28)), blue2=_m((.112, .117, .125), (.28, .32)), green=_m((.068, .070, .076), (.25, .29)), red=_p((.33, .026, .016)), yellow=dict(_p((.52, .250, .022)), hand=1), yellow2=_p((.50, .250, .028)), yellowsheet=_m((.112, .116, .123), (.29, .33)), graphite=_p((.045, .047, .050), .8, (.50, .60)),
    sign2=_p((.72, .17, .010), .5), sign=_p((.72, .42, .010), .5), hazard=_p((.66, .34, .010), 1.3), hazard2=_p((.020, .021, .023), 1.3), ink=_r((.010, .010, .011), 'plain', 0., (.42, .55), 'smooth'), black=_r((.013, .013, .0135), 'plain', 0., (.42, .56), 'smooth'), strip=_r((.30, .33, .27), 'plain', 0., (.35, .5), 'smooth'),
    cast=_r((.052, .054, .057), 'cast', 0., (.50, .66), 'blot', .35, .6, .16), engine=_r((.052, .054, .057), 'cast', 0., (.46, .62), 'blot', .35, .5, .12), steel=_r((.56, .56, .56), 'brushed', 1., (.27, .35), 'smooth', 0, .25, .02), tool=_r((.40, .405, .41), 'brushed', 1., (.22, .32), 'smooth', 0, .25, .04), alu=_r((.62, .63, .64), 'zinc', 1., (.38, .46), 'smooth', 0, .25, .03),
    blade=_r((.200, .196, .190), 'brushed', 1., (.36, .42), 'smooth', 0, .15, .02), blade2=_r((.095, .088, .078), 'brushed', 1., (.44, .56), 'blot', 0, .5, .08), nameplate=_r((.50, .51, .52), 'brushed', 1., (.34, .38), 'smooth', 0, .08, .01), bright=_r((.66, .66, .66), 'plain', 1., (.10, .14), 'smooth', 0, .03, .0), zinc=_r((.50, .52, .54), 'zinc', 1., (.34, .46), 'smooth', 0, .3, .05), zinc2=_r((.44, .46, .48), 'zinc', 1., (.38, .60), 'blot', 0, .4, .16), weld=_r((.30, .28, .26), 'zinc', 1., (.34, .58), 'blot', 0, .3, .30), copper=_r((.80, .40, .25), 'polished', 1., (.22, .42), 'worn', 0, .35, .12), brass=_r((.78, .56, .26), 'polished', 1., (.20, .38), 'worn', 0, .3, .10),
    hot=_r((.30, .275, .25), 'zinc', 1., (.36, .60), 'worn', 0, .35, .20), tint=_r((.47, .43, .39), 'brushed', 1., (.28, .40), 'worn', 0, .2, .08), rubber=_r((.012, .012, .0125), 'rubber', 0., (.70, .88), 'blot', 0, .6, .12), rubedge=_r((.030, .030, .031), 'rubber', 0., (.72, .88), 'blot', 0, .6, .12), concrete=_r((.34, .335, .32), 'concrete', 0., (.74, .92), 'stone', 0, .5, .22), slab=_r((.128, .129, .131), 'plain', 0., (.62, .90), 'stone', 0, .55, .22) | dict(scan=('concrete_floor_02', 2.4, .42)), field1=_r((.105, .100, .094), 'concrete', 0., (.78, .93), 'stone', 0, .5, .24), field2=_r((.150, .142, .130), 'concrete', 0., (.78, .93), 'stone', 0, .5, .24), field3=_r((.075, .073, .071), 'concrete', 0., (.74, .90), 'stone', 0, .5, .20), clay=_r((.120, .078, .050), 'concrete', 0., (.86, .96), 'stone', 0, .5, .16))
GRAIN = ['paint', 'cast', 'brushed', 'polished', 'zinc', 'rubber', 'concrete', 'plain']; TILE = .5   # as in skin.py
CALM = .10 if NEW else 1.   # how strongly a coat varies over a face
made = {}
def stuff(name, period=None):
    """period: centimetres along X after which the stains come round again, for what is laid end to end"""
    key = name, period
    if key in made: return made[key]
    if LOOK == 'real' and name in REAL: m = made[key] = real(name, period); return m
    k = dict(grain=0., worn=0, dirt=.5, r=(.4, .6), metal=0., spangle=0., stripe=0., oil=.82, seep=.04); k.update(KIND[name]); m = made[key] = bpy.data.materials.new('S_' + name); m.use_nodes = True
    t = m.node_tree; new, l = t.nodes.new, t.links.new; t.nodes.clear()
    def do(op, *a, clamp=False):
        n = new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate(a): l(v, n.inputs[i]) if not isinstance(v, (int, float)) else setattr(n.inputs[i], 'default_value', v)
        return n.outputs[0]
    def step(v, a, b, lo=0., hi=1.): n = new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; l(v, n.inputs[0]); [setattr(n.inputs[i + 1], 'default_value', q) for i, q in enumerate((a, b, lo, hi))]; return n.outputs[0]
    def mix(f, a, b):
        n = new('ShaderNodeMix'); n.data_type = 'RGBA'; l(f, n.inputs[0]) if not isinstance(f, (int, float)) else setattr(n.inputs[0], 'default_value', f)
        for i, v in ((6, a), (7, b)): setattr(n.inputs[i], 'default_value', (*v, 1)) if isinstance(v, tuple) else l(v, n.inputs[i])
        return n.outputs[2]
    at = new('ShaderNodeTexCoord').outputs['Object']; s = new('ShaderNodeSeparateXYZ'); l(at, s.inputs[0]); x, y, z = s.outputs
    if period: P = period * .01; a = do('MULTIPLY', x, 2 * pi / P); x0, w0 = do('MULTIPLY', do('COSINE', a), P / 2 / pi), do('MULTIPLY', do('SINE', a), P / 2 / pi)
    else: x0, w0 = x, 0.
    def fog(size, detail=5, squash=(1, 1, 1), off=0., rough=.6): # clouds of about this many centimetres
        n = new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; f = 100 / size; c = new('ShaderNodeCombineXYZ')
        for i, (v, q) in enumerate(zip((x0, y, z), squash)): l(do('MULTIPLY', v, f * q), c.inputs[i])
        l(c.outputs[0], n.inputs['Vector']); l(do('MULTIPLY_ADD', w0, f * squash[0], off), n.inputs['W']) if period else setattr(n.inputs['W'], 'default_value', off); return n.outputs['Fac']
    bev = new('ShaderNodeBevel'); bev.samples = 4 if QUICK else 8; bev.inputs['Radius'].default_value = .0022; geo = new('ShaderNodeNewGeometry')
    wide = new('ShaderNodeBevel'); wide.samples = 4 if QUICK else 8; wide.inputs['Radius'].default_value = .011
    def off_flat(b): d = new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; l(b.outputs[0], d.inputs[0]); l(geo.outputs['True Normal'], d.inputs[1]); return do('SUBTRACT', 1., d.outputs['Value'])
    ao = new('ShaderNodeAmbientOcclusion'); ao.samples = 6 if QUICK else 12; ao.inputs['Distance'].default_value = .06; near = do('SUBTRACT', 1., ao.outputs['AO'])
    far = new('ShaderNodeAmbientOcclusion'); far.samples = 6 if QUICK else 12; far.inputs['Distance'].default_value = .30
    n3 = new('ShaderNodeSeparateXYZ'); l(geo.outputs['True Normal'], n3.inputs[0]); up = step(n3.outputs[2], .55, .95); side = step(do('ABSOLUTE', n3.outputs[2]), .6, .2)
    fine, mid, big = fog(.9, 3), fog(3.2, 6), fog(24, 5, off=3.)
    convex = do('MULTIPLY', step(off_flat(wide), .004, .10), step(near, .55, .25))
    rim = new('ShaderNodeBevel'); rim.samples = 4 if QUICK else 10; rim.inputs['Radius'].default_value = .045; rim = step(off_flat(rim), .004, .09)   # within a hand of an edge or of what is bolted on
    if 'sheet' in k: rim = .10   # a thin sheet is near an edge everywhere
    def above(depth, length): # is there something over this place, this near? 1 right under it, 0 at the length. depth: from how far out of the face one looks up; less than nothing: how near is the face's own upper edge
        q = new('ShaderNodeVectorMath'); q.operation = 'MULTIPLY_ADD'; l(geo.outputs['True Normal'], q.inputs[0]); q.inputs[1].default_value = (depth,) * 3; l(geo.outputs['Position'], q.inputs[2]); c = new('ShaderNodeRaycast'); l(q.outputs[0], c.inputs['Position']); z_ = new('ShaderNodeCombineXYZ'); z_.inputs[2].default_value = 1; way = z_.outputs[0]
        if 'sheet' in k: # up along the plate: straight up from under one that leans, there is always the plate itself
            f = new('ShaderNodeVectorMath'); f.operation = 'SCALE'; l(geo.outputs['True Normal'], f.inputs[0]); g_ = new('ShaderNodeSeparateXYZ'); l(geo.outputs['True Normal'], g_.inputs[0]); l(g_.outputs[2], f.inputs['Scale']); h = new('ShaderNodeVectorMath'); h.operation = 'SUBTRACT'; l(way, h.inputs[0]); l(f.outputs[0], h.inputs[1]); way = h.outputs[0]
        l(way, c.inputs['Direction']); c.inputs['Length'].default_value = length
        return do('MULTIPLY', do('MULTIPLY', c.outputs['Is Hit'], step(c.outputs['Hit Distance'], length, length * .05)), side)
    drips = step(fog(.9, 4, (1, 1, .035), 191.), .44, .64); under = do('MULTIPLY', above(.004, .20), drips); fromtop = do('MULTIPLY', above(-.004, .30), do('MULTIPLY', drips, step(fog(9, 4, off=195.), .46, .66)))   # water comes down from bolts and ledges, and over the upper edge
    if 'sheet' in k: fromtop = 0.   # and one that leans has its own other side above it
    # paint, a little faded and uneven; or bare metal
    c0 = tuple(k['c']); q = (CALM * (.4 if k['metal'] and NEW else 1.)) if name not in ('bark', 'wood', 'wood2', 'wood3', 'leaf', 'leaf2', 'soil', 'coal', 'rubble', 'brick', 'crown') else 1.; base = mix(step(big, .32, .68), tuple(v * (1 - .16 * q) for v in c0), tuple(min(1, v * (1 + .13 * q)) for v in c0)); base = mix(do('MULTIPLY', step(mid, .4, .75), .22 * q), base, tuple(v * .6 + .02 for v in c0))
    if k['stripe']: base = mix(step(do('ABSOLUTE', do('SUBTRACT', do('FRACT', do('DIVIDE', do('ADD', do('ADD', x, y), z), k['stripe'] * .02)), .5)), .238, .262, 1., 0.), base, (.022, .022, .023))
    metal, rough = k['metal'], step(do('ADD', do('MULTIPLY', mid, .6), do('MULTIPLY', fine, .4)), .35, .65, *k['r']); high = do('MULTIPLY', fine, .10)
    if k['grain']: # bark: plates along the log with deep cracks between
        g = do('MULTIPLY', step(fog(1.5, 4, (.16, 1, 1), 151.), .40, .56), step(fog(4., 3, (.35, 1, 1), 161.), .30, .46)); base = mix(g, (.022, .015, .011), base); high = do('ADD', high, do('MULTIPLY', g, 4.))
    if 'rock' in k: # broken rock: rough grain, darker and paler minerals
        g = fog(1.3, 7, off=241.); base = mix(step(g, .36, .64), tuple(v * .42 for v in c0), tuple(v * 1.55 for v in c0)); base = mix(do('MULTIPLY', step(fog(5, 5, off=251.), .5, .68), .6), base, (.13, .085, .058)); high = do('ADD', high, do('MULTIPLY', g, 6.))
    if 'acid' in k: # what ran over from the caps and dried: brown runs with a pale edge, and a film low down
        g = do('MULTIPLY', do('MULTIPLY', side, step(fog(1.5, 4, (1, 1, .06), 261.), .54, .66)), step(fog(12, 4, off=265.), .46, .60)); base = mix(do('MULTIPLY', g, .7), base, (.20, .115, .045)); base = mix(do('MULTIPLY', step(fog(5, 6, off=271.), .55, .75), .35), base, (.26, .23, .17)); rough = do('ADD', rough, do('MULTIPLY', g, .3))
    if k['spangle']: # the frost flowers of hot zinc
        v = new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 1; v.voronoi_dimensions = '4D'; c = new('ShaderNodeCombineXYZ'); [l(do('MULTIPLY', q, 100 / 1.5), c.inputs[i]) for i, q in enumerate((x0, y, z))]; l(c.outputs[0], v.inputs['Vector']); period and l(do('MULTIPLY', w0, 100 / 1.5), v.inputs['W'])
        g = new('ShaderNodeSeparateColor'); l(v.outputs['Color'], g.inputs[0]); base = mix(do('MULTIPLY', g.outputs[0], .22), base, (.24, .25, .26)); rough = do('MULTIPLY_ADD', g.outputs[1], .12, rough)
    if k['worn']: # rubbed edges, small chips; grey primer round the bare steel, rust in the older ones
        w = k['worn']; edge = do('MULTIPLY', convex, step(do('ADD', do('MULTIPLY', fog(2.4, 4, off=7.), .55), do('MULTIPLY', fog(9, 4, off=9.), .45)), .575 - .22 * w, .685 - .22 * w)); spots = 0. if NEW else do('MULTIPLY', step(fog(2., 4, off=17.), .685 - .085 * w, .715 - .085 * w), do('MULTIPLY', step(fog(18, 4, off=21.), .44, .60), do('MULTIPLY_ADD', rim, .90, .04))); bare = do('MAXIMUM', edge, spots, clamp=True)
        halo = do('MAXIMUM', do('MULTIPLY', convex, step(fog(3.5, 6, off=31.), .5, .72)), step(fog(2., 4, off=17.), .64 - .085 * w, .70 - .085 * w)); halo = do('MULTIPLY', do('MULTIPLY', halo, step(fog(18, 4, off=21.), .42, .58)), do('MULTIPLY_ADD', rim, .94, .06)); weep = do('ADD', do('MULTIPLY', under, step(fog(11, 4, off=181.), .40, .64)), do('MULTIPLY', fromtop, .55), clamp=True); halo = do('MAXIMUM', halo, do('MULTIPLY', weep, min(1., .95 * w)))   # rust weeps down from bolts, ledges and edges, and stays where it began
        old = step(fog(7, 5, off=41.), .42, .60)
        halo = do('MULTIPLY', halo, 0.) if NEW else halo; old = do('MULTIPLY', old, 0.) if NEW else old   # today: where hands and feet rub, bright metal, and no rust
        base = mix(do('MULTIPLY', halo, .72), base, mix(fine, (.095, .040, .018), (.19, .092, .042))); base = mix(bare, base, mix(old, (.30, .29, .275), (.115, .050, .024)))
        shine = do('MULTIPLY', bare, do('SUBTRACT', 1., old)); metal = do('MULTIPLY_ADD', shine, .9, metal, clamp=True); rough = do('ADD', do('MULTIPLY', rough, do('SUBTRACT', 1., bare)), do('MULTIPLY', bare, do('MULTIPLY_ADD', old, .42, .36))); high = do('SUBTRACT', high, do('MULTIPLY', bare, .5))
    else:
        halo = do('MULTIPLY', step(fog(6, 6, off=11.), .56, .74), step(near, .05, .5)); base = mix(do('MULTIPLY', halo, .6 if k['metal'] and not NEW else 0.), base, (.13, .065, .035)); metal = do('MULTIPLY', metal, do('SUBTRACT', 1., do('MULTIPLY', halo, .8)))
    ground = new('ShaderNodeValue'); ground.name = 'GROUND'; ground.outputs[0].default_value = 0
    # grease and soot where nothing wipes, runs of water on what stands, dust on what lies
    d = k['dirt']; corner = do('MULTIPLY', step(near, .18, .75), step(fog(4, 5, off=51.), .25, .62)); shade = step(far.outputs['AO'], .75, .25)
    runs = do('ADD', do('MULTIPLY', fromtop, .8), do('MULTIPLY', under, .6), clamp=True); soot = do('MULTIPLY', do('ADD', do('ADD', do('MULTIPLY', corner, .85), do('MULTIPLY', runs, .45)), do('MULTIPLY', shade, .30)), d, clamp=True)
    base = mix(soot, base, (.030, .026, .021)); dust = do('MULTIPLY', do('ADD', do('MULTIPLY', up, step(fog(5, 6, off=81.), .30, .75, .15, .85)), do('MULTIPLY', step(fog(13, 6, off=91.), .52, .78), .06 if NEW else .30)), d, clamp=True)
    base = mix(do('MULTIPLY', dust, .75), base, (.205, .175, .135))
    low = do('MULTIPLY', do('MULTIPLY', ground.outputs[0], step(do('ADD', z, do('MULTIPLY', do('SUBTRACT', fog(7, 5, off=101.), .5), -.34)), .20, .015)), step(fog(2.4, 5, off=111.), .30, .52, .55, 1.)); 
    if NEW: # dust and splashes that thin out over the lowest metre, streaks that rain has drawn through it
        m_ = do('MULTIPLY', do('MULTIPLY', ground.outputs[0], step(do('ADD', z, do('MULTIPLY', do('SUBTRACT', fog(30, 5, off=311.), .5), -1.)), 1.25, .15)), do('MULTIPLY_ADD', step(fog(3.2, 5, (1, 1, .10), 321.), .38, .62), .55, .25)); base = mix(do('MULTIPLY', m_, .42 * min(1., k['dirt'] * 1.3)), base, (.17, .145, .115)); low = do('MULTIPLY', low, .7)
    base = mix(do('MULTIPLY', low, .86), base, mix(mid, (.070, .050, .034), (.165, .125, .085)))   # what rain and boots throw up from the ground
    for u_, v_, r_ in k.get('soot', ()): # black round a place where smoke gets out, ragged and thinner outward
        q_ = do('SQRT', do('ADD', do('POWER', do('SUBTRACT', x, u_), 2.), do('POWER', do('SUBTRACT', y, v_), 2.))); q_ = do('MULTIPLY', step(do('ADD', q_, do('MULTIPLY', do('SUBTRACT', fog(9, 6, off=211.), .5), .34)), r_ * 1.25, r_ * .45), .95); base = mix(q_, base, (.017, .015, .014)); soot = do('MAXIMUM', soot, q_)
    for kind, c, size, force in MARKS: # smoke does not stop at the paint: brick beside a fire is black too
        if kind != 'soot': continue
        r3 = size if isinstance(size, tuple) else (size,) * 3; q_ = do('SQRT', do('ADD', do('ADD', *(do('POWER', do('DIVIDE', do('SUBTRACT', v, c[i] * .01), r3[i] * .01), 2.) for i, v in enumerate((x, y)))), do('POWER', do('DIVIDE', do('SUBTRACT', z, c[2] * .01), r3[2] * .01), 2.))); q_ = do('MULTIPLY', step(do('ADD', q_, do('MULTIPLY', do('SUBTRACT', fog(9, 6, off=411.), .5), 1.1)), 1., .30), .88 * force); base = mix(q_, base, (.013, .012, .011)); soot = do('MAXIMUM', soot, q_)
    if 'black' in k: q_ = step(z, *k['black'], 1., 0.); base = mix(q_, base, (.002, .002, .002)); dust = do('MULTIPLY', dust, do('SUBTRACT', 1., q_))   # an electrode loses its grey toward its glowing end
    cover = do('MAXIMUM', do('MAXIMUM', soot, dust), low); metal = do('MULTIPLY', metal, do('SUBTRACT', 1., do('MULTIPLY', cover, .9)), clamp=True); rough = do('ADD', do('MULTIPLY', rough, do('SUBTRACT', 1., cover)), do('MULTIPLY', cover, .84), clamp=True)
    leak = do('MULTIPLY', do('MULTIPLY', do('MAXIMUM', do('MULTIPLY', up, step(fog(11, 3 if k['oil'] > .5 else 5, off=121.), .60, .60 + k['seep'])), do('MULTIPLY', do('MULTIPLY', side, step(fog(3.4, 3, (1, 1, .05), 131.), .66, .72)), step(fog(26, 3, off=141.), .52, .60))), ground.outputs[0]), k['oil'])   # oil: pools on what lies, long tongues on what stands
    base = mix(leak, base, (.010, .008, .006)); rough = do('ADD', do('MULTIPLY', rough, do('SUBTRACT', 1., leak)), do('MULTIPLY', leak, .22), clamp=True); metal = do('MULTIPLY', metal, do('SUBTRACT', 1., leak), clamp=True)
    bp = new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .0007; l(do('ADD', do('ADD', high, do('MULTIPLY', mid, .25)), do('MULTIPLY', fog(34, 2, off=301.), 5.) if NEW and k['worn'] else 0.), bp.inputs['Height'])   # sheet is never quite flat; l(bev.outputs[0], bp.inputs['Normal'])
    b = new('ShaderNodeBsdfPrincipled'); l(base, b.inputs['Base Color']); l(rough, b.inputs['Roughness']); l(metal, b.inputs['Metallic']) if not isinstance(metal, float) else None; l(bp.outputs[0], b.inputs['Normal']); o = new('ShaderNodeOutputMaterial'); l(b.outputs[0], o.inputs[0]); e = new('ShaderNodeEmission'); e.name = 'E'
    orm = new('ShaderNodeCombineColor'); l(far.outputs['AO'], orm.inputs[0]); l(rough, orm.inputs[1]); l(metal, orm.inputs[2]) if not isinstance(metal, float) else setattr(orm.inputs[2], 'default_value', metal)
    m['go'] = 1; WIRE[m.name] = (base, orm.outputs[0], b.outputs[0], e, o); return m
WIRE = {}
MARKS = []   # (kind, middle, radius or three, how strong), centimetres: soot, oil, heat, rub, dust, chips, slag. Set for each machine before its first stuff is asked for (bigworks.go)
def real(name, period=None): # one even colour or metal; what lies on it has a cause and the outline of a photograph
    k = REAL[name]; ore = 0. if 'coat' in k else k['metal']; pale = max(k['c']) > .2; m = bpy.data.materials.new('S_' + name); m.use_nodes = True; t = m.node_tree; new, l = t.nodes.new, t.links.new; t.nodes.clear()
    def put(v, to): l(v, to) if not isinstance(v, (int, float, tuple)) else setattr(to, 'default_value', (*v, 1) if isinstance(v, tuple) else v)
    def do(op, *a, clamp=False): n = new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp; [put(v, n.inputs[i]) for i, v in enumerate(a)]; return n.outputs[0]
    def step(v, a, b, lo=0., hi=1.): n = new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; [put(q, n.inputs[i]) for i, q in enumerate((v, a, b, lo, hi))]; return n.outputs[0]
    def mix(f, a, b): n = new('ShaderNodeMix'); n.data_type = 'RGBA'; put(f, n.inputs[0]); put(a, n.inputs[6]); put(b, n.inputs[7]); return n.outputs[2]
    at, geo = new('ShaderNodeTexCoord').outputs['Object'], new('ShaderNodeNewGeometry'); s = new('ShaderNodeSeparateXYZ'); l(at, s.inputs[0]); z = s.outputs[2]; spot = at
    if not period: # each sheet is its own piece of metal: the same stain must not come back panel after panel
        r_ = new('ShaderNodeVectorMath'); r_.operation = 'SCALE'; r_.inputs[0].default_value = (7.3, 13.1, 5.7); l(geo.outputs['Random Per Island'], r_.inputs['Scale']); a_ = new('ShaderNodeVectorMath'); l(at, a_.inputs[0]); l(r_.outputs[0], a_.inputs[1]); spot = a_.outputs[0]
    def photo(what, size, shift=(0, 0, 0), tall=1., soft_=.12): # metres that one sheet covers; its tones are spread evenly, so > .9 is a tenth of the surface
        n = new('ShaderNodeTexImage'); n.image = bpy.data.images.load(str(ROOT / 'Art/skin' / f'{what}.jpg'), check_existing=True); n.image.colorspace_settings.name = 'Non-Color'; n.projection = 'BOX'; n.projection_blend = soft_; g = new('ShaderNodeMapping'); l(spot, g.inputs[0]); q = period * .01 / max(1, round(period * .01 / size)) if period else size
        g.inputs['Scale'].default_value = (1 / q, 1 / size, tall / size); g.inputs['Location'].default_value = shift; l(g.outputs[0], n.inputs[0]); return n.outputs[0]
    def bent(radius, n): b = new('ShaderNodeBevel'); b.samples = 4 if QUICK else n; b.inputs['Radius'].default_value = radius; d = new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; l(b.outputs[0], d.inputs[0]); l(geo.outputs['True Normal'], d.inputs[1]); return b, do('SUBTRACT', 1., d.outputs['Value'])
    def shut(d):
        a = new('ShaderNodeAmbientOcclusion'); a.samples = 6 if QUICK else 24; a.inputs['Distance'].default_value = d
        return do('MAXIMUM', a.outputs['AO'], 1.) if name == 'bright' else a.outputs['AO']   # ground rods: something slides along them, and where it stood in the bake it must leave no ring
    near, far = do('SUBTRACT', 1., shut(.055)), shut(.30); n3 = new('ShaderNodeSeparateXYZ'); l(geo.outputs['True Normal'], n3.inputs[0]); up = step(n3.outputs[2], .6, .95)
    bev, _ = bent(.0018, 8); _, wide = bent(.014 if 'coat' in k else .007, 8); convex = do('MULTIPLY', step(wide, .004, .08), step(near, .5, .2)); grime, blot = photo('grime', .9, (.3, .1, .7)), photo('blot', 1.3, (.6, .2, .4)); place = photo('stone', 2.7, (.17, .43, .81))
    # painted sheet: three sizes that never line up; one alone shows from afar as scales
    c0 = k['c']; T = k['tone']; tone = step(do('ADD', do('MULTIPLY', photo(k['by'], 1.73, (.31, .17, .73), soft_=.5), .46), do('ADD', do('MULTIPLY', photo(k['by'], .61, (.7, .4, .2), soft_=.5), .36), do('MULTIPLY', photo(k['by'], .22, soft_=.5), .18))), .06, .94) if 'coat' in k else photo(k['by'], .8 if k['metal'] else 1.1); base = mix(tone, tuple(v * (1 - T) for v in c0), tuple(min(1., v * (1 + T)) for v in c0)); rough, metal, high = step(tone, 0., 1., *k['r']), k['metal'], 0.
    if 'scan' in k: # a photograph laid as large as the real thing gives the light and dark, not its colour: (which, metres, how much of it)
        n = new('ShaderNodeTexImage'); n.image = bpy.data.images.load(str(ROOT / 'Art/polyhaven' / k['scan'][0] / f"{k['scan'][0]}_Diffuse.jpg"), check_existing=True); n.projection = 'BOX'; n.projection_blend = .1; g = new('ShaderNodeMapping'); l(spot, g.inputs[0]); g.inputs['Scale'].default_value = (1 / k['scan'][1],) * 3; l(g.outputs[0], n.inputs[0])
        lum = new('ShaderNodeRGBToBW'); l(n.outputs[0], lum.inputs[0]); w = new('ShaderNodeVectorMath'); w.operation = 'SCALE'; l(base, w.inputs[0]); l(do('ADD', 1 - k['scan'][2], do('MULTIPLY', lum.outputs[0], k['scan'][2] * SCAN)), w.inputs['Scale']); base = w.outputs[0]; high = do('MULTIPLY', lum.outputs[0], 9.); rough = do('SUBTRACT', rough, do('MULTIPLY', step(blot, .72, .95), .22))   # here and there soles and wheels have polished it
    if k['worn']: # chipped: here and there on an edge, and very seldom a scratch across a face. crisp, bright, a little brown in the oldest ones
        chip = photo('chips', .55, (.2, .5, .1)); w = k['worn']; some = step(place, 1 - .34 * w, 1 - .16 * w); more = do('MULTIPLY', do('MULTIPLY', convex, some), .25)
        if 'hand' in k: more = do('MAXIMUM', more, do('MULTIPLY', up, step(blot, .35, .95, .02, .30)))   # hands on a rail, soles on an edge
        bare = step(do('ADD', chip, more), 1.02, 1.035); line = do('MULTIPLY', step(photo('scratch', .7, (.4, .3, .9)), .985, .995), step(blot, .90, .97))
        base = mix(do('MULTIPLY', line, .35 * w, clamp=True), base, tuple(min(1., v * 1.5 + .03) for v in c0)); base = mix(bare, base, mix(step(grime, .80, .88), (.42, .41, .40), (.12, .052, .026))); shine = do('MULTIPLY', bare, step(grime, .88, .80)); metal = do('MAXIMUM', shine, k['metal']); rough = do('ADD', do('MULTIPLY', rough, do('SUBTRACT', 1., bare)), do('MULTIPLY', bare, .40))   # the chip itself is a tenth of a millimetre deep: its colour tells it, a dent of its own would only cost time
    if 'coat' in k: rub_ = do('MULTIPLY', convex, step(do('ADD', do('MULTIPLY', grime, .45), do('MULTIPLY', place, .75)), .35, .75, .30, 1.)); base = mix(rub_, base, tuple(min(.31, v * 1.4 + .17) for v in c0)); metal = do('MULTIPLY', metal, do('SUBTRACT', 1., do('MULTIPLY', rub_, .7))); rough = do('ADD', rough, do('MULTIPLY', rub_, .12))   # its edges catch the light, that is what one reads a dark shape by
    # grease in the joints, dust on what lies, a splash low down
    ground = new('ShaderNodeValue'); ground.name = 'GROUND'; ground.outputs[0].default_value = 0; d = k['dirt']; fine = photo('grime', .33, (.9, .2, .6)); grease = do('MULTIPLY', do('MULTIPLY', step(near, .30, .95), step(fine, .15, .85, .55, 1.)), min(1., d * 1.4) * (.45 if ore else 1.)); base = mix(grease, base, (.022, .020, .018)); inside = do('MULTIPLY', step(far, .55, .10), .45 * d); inside = do('MULTIPLY', inside, .35) if ore else inside; base = mix(do('MULTIPLY', inside, .4) if 'coat' in k else inside, base, (.030, .027, .024))
    dust = do('MULTIPLY', do('MULTIPLY', up, step(do('ADD', do('MULTIPLY', fine, .45), do('MULTIPLY', near, 1.)), .20, .95, .12, .60)), d * (.35 if ore else 1.)); low = do('MULTIPLY', do('MULTIPLY', do('MULTIPLY', ground.outputs[0], .5 if ore else 1.), do('ADD', do('MULTIPLY', step(do('ADD', z, do('MULTIPLY', grime, .20)), .62, .05), .7), do('MULTIPLY', step(do('ADD', z, do('MULTIPLY', grime, .55)), 1.35, .35), .42 if pale else .10))), step(fine, .15, .85, .35, .85)); soil = do('MULTIPLY', do('MAXIMUM', dust, low), 1. if pale else .62); base = mix(soil, base, (.215, .195, .170))
    if not ore: # rain draws dust down from ledges and blades; hands leave a film round what one takes hold of; a large sheet is never quite flat
        q = new('ShaderNodeVectorMath'); q.operation = 'MULTIPLY_ADD'; l(geo.outputs['True Normal'], q.inputs[0]); q.inputs[1].default_value = (.004,) * 3; l(geo.outputs['Position'], q.inputs[2]); ray = new('ShaderNodeRaycast'); l(q.outputs[0], ray.inputs['Position']); ray.inputs['Direction'].default_value = (0, 0, 1); ray.inputs['Length'].default_value = 1.1
        side = step(do('ABSOLUTE', n3.outputs[2]), .5, .1); run = do('MULTIPLY', do('MULTIPLY', do('MULTIPLY', ray.outputs['Is Hit'], step(ray.outputs['Hit Distance'], 1.1, .03)), side), step(photo('grime', .5, (.1, .6, .2), .07), .55, .95)); base = mix(do('MULTIPLY', run, (.55 if pale else .10 if 'coat' in k else .30) * d), base, (.13, .118, .10)); rough = do('ADD', rough, do('MULTIPLY', run, .04 if 'coat' in k else .14)); veil = do('MULTIPLY', side, step(photo('grime', .8, (.7, .3, .5), .05), .45, 1.)); base = mix(do('MULTIPLY', veil, (.13 if pale else 0.) * d), base, (.17, .155, .135)); rough = do('ADD', rough, do('MULTIPLY', veil, .07 if pale else 0.))
        film = do('MULTIPLY', step(do('SUBTRACT', 1., shut(.14)), .10, .45), step(fine, .30, .90)); base = mix(do('MULTIPLY', film, (.08 if 'coat' in k else .30) * d), base, (.10, .09, .08)); wave = new('ShaderNodeTexNoise'); wave.inputs['Scale'].default_value = 2.6; wave.inputs['Detail'].default_value = 1.; l(at, wave.inputs['Vector']); high = do('ADD', high, do('MULTIPLY', wave.outputs[0], 0. if 'coat' in k else 5.))
    cover = do('MAXIMUM', soil, inside); metal = do('MULTIPLY', metal, do('SUBTRACT', 1., do('MAXIMUM', cover, grease)), clamp=True); rough = do('ADD', do('MULTIPLY', rough, do('SUBTRACT', 1., cover)), do('MULTIPLY', cover, .82)); rough = do('ADD', do('MULTIPLY', rough, do('SUBTRACT', 1., grease)), do('MULTIPLY', grease, .38), clamp=True)
    for kind, c, size, force in sorted(MARKS, key=lambda v: v[0] != 'heat'): # the colours of heat lie under the soot. What this very machine has left on itself, where it does it
        if (kind == 'heat' and not ore) or (kind in ('rub', 'scrape') and (ore or name in ('rubber', 'rubedge', 'wood', 'concrete', 'slab', 'ink', 'black'))): continue
        q = new('ShaderNodeVectorMath'); q.operation = 'SUBTRACT'; l(at, q.inputs[0]); q.inputs[1].default_value = [v * .01 for v in c]; w = new('ShaderNodeVectorMath'); w.operation = 'DIVIDE'; l(q.outputs[0], w.inputs[0]); w.inputs[1].default_value = [v * .01 for v in (size if isinstance(size, tuple) else (size,) * 3)]; q = new('ShaderNodeVectorMath'); q.operation = 'LENGTH'; l(w.outputs[0], q.inputs[0]); q = q.outputs['Value']; torn = do('ADD', q, do('MULTIPLY', do('SUBTRACT', fine, .5), .55))   # a ragged border, never a ring
        if kind == 'heat': # steel turns straw, brown, violet and blue, the nearer to the fire the bluer
            tint_ = mix(step(q, .55, .20), mix(step(q, .85, .50), (.50, .40, .24), (.30, .16, .13)), (.13, .16, .27)); base = mix(do('MULTIPLY', step(q, 1., .70), force), base, tint_); rough = do('ADD', rough, do('MULTIPLY', step(q, .8, .2), .08 * force)); continue
        colour, gloss, bare, f = dict(soot=((.098, .080, .064), .97, 0., do('MULTIPLY', step(torn, 1., .15), step(fine, .0, .8, .55, 1.))), oil=((.011, .009, .007), .15, 0., do('MULTIPLY', step(torn, .95, .70), do('MAXIMUM', up, do('MULTIPLY', step(photo('grime', .28, (.2, .8, .5), .12), .62, .74), .9)))), scrape=((.46, .45, .44), .34, 1., do('MULTIPLY', step(torn, 1., .4), do('MAXIMUM', do('MULTIPLY', convex, .9), step(photo('scratch', .24, (.2, .7, .5)), .62, .90)))), rub=((.44, .43, .42), .32, 1., do('MULTIPLY', step(torn, 1., .35), do('MAXIMUM', do('MULTIPLY', convex, .95), do('MAXIMUM', do('MULTIPLY', step(photo('scratch', .32, (.7, .1, .4)), .90, .99), .75), do('MULTIPLY', step(grime, .55, 1.), .16))))),
            dust=((.235, .212, .180), .92, 0., do('MULTIPLY', step(torn, 1., .30), do('MULTIPLY', up, step(fine, .05, .70, .35, 1.)))), chips=((.40, .265, .140), .88, 0., do('MULTIPLY', step(torn, 1., .45), do('MULTIPLY', up, step(photo('chips', .30, (.4, .1, .6)), .52, .60)))), slag=(mix(step(grime, .55, .80), (.20, .185, .170), (.17, .075, .032)), .82, 0., do('MULTIPLY', step(torn, 1., .50), step(photo('stone', .35, (.3, .6, .2)), .46, .56))))[kind]
        f = do('MULTIPLY', f, force, clamp=True); base = mix(f, base, colour); rough = do('ADD', do('MULTIPLY', rough, do('SUBTRACT', 1., f)), do('MULTIPLY', f, gloss), clamp=True); metal = do('ADD', do('MULTIPLY', metal, do('SUBTRACT', 1., f)), do('MULTIPLY', f, bare), clamp=True)
    bp = new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; bp.inputs['Distance'].default_value = .0004; put(high, bp.inputs['Height']); None if name == 'bright' else l(bev.outputs[0], bp.inputs['Normal'])
    b = new('ShaderNodeBsdfPrincipled'); l(base, b.inputs['Base Color']); l(rough, b.inputs['Roughness']); l(metal, b.inputs['Metallic']); l(bp.outputs[0], b.inputs['Normal']); o = new('ShaderNodeOutputMaterial'); l(b.outputs[0], o.inputs[0]); e = new('ShaderNodeEmission'); e.name = 'E'
    orm = new('ShaderNodeCombineColor'); l(far, orm.inputs[0]); l(rough, orm.inputs[1]); l(metal, orm.inputs[2]); m['go'] = 1; WIRE[m.name] = (base, orm.outputs[0], b.outputs[0], e, o); return m
def weighted(o): # the large faces decide which way a corner looks: flat sheet stays flat, and its rounding runs into it without a line
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; q = o.modifiers.new('w', 'WEIGHTED_NORMAL'); q.keep_sharp = True; q.weight = 80; bpy.ops.object.modifier_apply(modifier='w')
def grain(o): # a second UV, in repeats of the grain's sheet and near nought (half floats), and which grain: red = (number + .5) / 8
    me = o.data; uv = (me.uv_layers.get('Grain') or me.uv_layers.new(name='Grain', do_init=False)).data; col = (me.color_attributes.get('Grain') or me.color_attributes.new('Grain', 'FLOAT_COLOR', 'CORNER')).data; me.color_attributes.active_color_name = 'Grain'; me.color_attributes.render_color_index = me.color_attributes.active_color_index
    own = [not m.name.startswith('S_') for m in me.materials]
    which = [GRAIN.index(REAL[n]['grain']) if (n := m.name.split('.')[0].replace('S_', '', 1)) in REAL else 7 for m in me.materials]; way = [max(range(3), key=lambda i: abs(p.normal[i]) + .001 * i) for p in me.polygons]; edge = {}; group = list(range(len(me.polygons)))
    def root(i):
        while group[i] != i: group[i] = group[group[i]]; i = group[i]
        return i
    for p in me.polygons:
        for e in p.edge_keys: edge.setdefault(e, []).append(p.index)
    for f in edge.values():
        for a, b in zip(f, f[1:]):
            if way[a] == way[b]: group[root(a)] = root(b)
    at = {}
    for p in me.polygons:
        i = way[p.index]; j, k = ((1, 2), (0, 2), (0, 1))[i]; q = [(me.vertices[v].co[j] / TILE, me.vertices[v].co[k] / TILE) for v in p.vertices]; at[p.index] = q; g = root(p.index); lo = edge.setdefault(('lo', g), [1e9, 1e9]); lo[0] = min(lo[0], *(a for a, _ in q)); lo[1] = min(lo[1], *(b for _, b in q))
    for p in me.polygons:
        lo = edge[('lo', root(p.index))]
        for c, (a, b) in zip(p.loop_indices, at[p.index]): uv[c].uv = a - math.floor(lo[0]), b - math.floor(lo[1]); col[c].color = (1, 1, 1, 1) if own[p.material_index] else ((which[p.material_index] + .5) / 8, 0, 0, 1) # a photographed surface of its own (bark) is multiplied by this in some viewers

# ---- shapes: centimetres; each returns its object. bend: cuts along X, for what the game bends
parts = []
def mesh(V, F, mat, flat=.6):
    me = bpy.data.meshes.new('p'); me.from_pydata([Vector(v) * .01 for v in V], [], F); me.materials.append(mat); b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for f in b.faces: f.smooth = True
    for e in b.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(4) < flat
    b.to_mesh(me); b.free(); o = bpy.data.objects.new('p', me); sc.collection.objects.link(o); parts.append(o); return o
def beam(prof, a, b, mat, cuts=1, flat=.6): # a profile [(y, z)] drawn along X from a to b
    n = len(prof); V = [(a + (b - a) * i / cuts, y, z) for i in range(cuts + 1) for y, z in prof]; F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(cuts) for j in range(n)]
    return mesh(V, F + [tuple(range(n)), tuple(range(cuts * n, cuts * n + n))], mat, flat)
def turn(o, rot=(0, 0, 0), at=(0, 0, 0)): o.data.transform(Matrix.Translation(Vector(at) * .01) @ Euler(rot).to_matrix().to_4x4()); return o
def box(at, size, mat, rot=(0, 0, 0)): w, d, h = (s / 2 for s in size); return turn(beam([(-d, -h), (d, -h), (d, h), (-d, h)], -w, w, mat), rot, at)
AX = dict(x=(0, 0, 0), y=(0, 0, pi / 2), z=(0, -pi / 2, 0))
def lathe(at, prof, mat, axis='x', n=16, flat=.6): # prof: (radius, how far along)
    if LOOK == 'real' and 7 < n < 14: n = 14
    V, F = [], []
    for r, h in prof: V += [(h, r * cos(2 * pi * (j + .5) / n), r * sin(2 * pi * (j + .5) / n)) for j in range(n)]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)] + [tuple(range(n)), tuple(range(len(V) - n, len(V)))]
    if LOOK == 'real' and prof[0] == prof[-1]: V = V[:-n]; F = [tuple(k % len(V) for k in f) for f in F[:-2]]   # a hoop: open in the middle
    return turn(mesh(V, F, mat, flat), AX[axis], at)
def plate(outline, a, b, mat, axis='y'): # a flat outline [(x, z)] from y a to b
    o = beam(outline, a, b, mat); o.data.transform(Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))); o.data.flip_normals(); return o
def soft(o, w=.5, n=1): # its corners taken off
    if LOOK == 'real' and w >= 1.4: n = max(n, 3)
    b = bmesh.new(); b.from_mesh(o.data); cut = set(bmesh.ops.bevel(b, geom=[e for e in b.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .8], offset=w * .01, segments=n, affect='EDGES', profile=.5, clamp_overlap=True)['faces'])
    for f in b.faces: f.smooth = True
    for e in b.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(4) < .9 and (all(f in cut for f in e.link_faces) or e.calc_face_angle(4) < (.42 if LOOK == 'real' else .1))   # what is flat stays flat: no shading that swells towards its corners
    b.to_mesh(o.data); b.free(); return o
def set_down(n0, at, yaw=0.): # what was made since n0, at the origin and looking along +X, put in its place
    m = Matrix.Translation(Vector(at) * .01) @ Matrix.Rotation(yaw, 4, 'Z'); [o.data.transform(m) for o in parts[n0:]]
def strut(a, b, prof, mat, up=(0, 0, 1)): # a profile [(side, up)] from a to b, whichever way that goes
    a, b = Vector(a), Vector(b); w = (b - a).normalized(); u = Vector(up); s = u.cross(w); s = s.normalized() if s.length > .05 else Vector((0, 1, 0)); u = w.cross(s); o = beam(prof, 0, (b - a).length, mat)
    m = Matrix((w, s, u)).transposed().to_4x4(); m.translation = a * .01; o.data.transform(m); 'yellow' in o.data.materials[0].name and (b - a).length > 30 and max(abs(c) for q in prof for c in q) < 3 and max(q[1] for q in prof) > .55 and ENDS.append((o, len(prof), .01)); return o   # a hand rail (ladders are flatter); its ends are looked at as a pipe's
def sq(w, h=None): h = h or w; return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
def angle(w, t=.7): return [(0, 0), (w, 0), (w, t), (t, t), (t, w), (0, w)]
def channel(w, h, t=.8): return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, -h / 2 + t), (-w / 2 + t, -h / 2 + t), (-w / 2 + t, h / 2 - t), (w / 2, h / 2 - t), (w / 2, h / 2), (-w / 2, h / 2)]
def hbeam(w, h, t=.9): a, c = w / 2, h / 2; return [(-a, -c), (a, -c), (a, -c + t), (t / 2, -c + t), (t / 2, c - t), (a, c - t), (a, c), (-a, c), (-a, c - t), (-t / 2, c - t), (-t / 2, -c + t), (-a, -c + t)]
def weld(pts, r=.8, mat='weld'): return tube(pts, r, mat if not isinstance(mat, str) else stuff(mat), 5) # a bead laid along a seam
def seam(at, size, face, r=.8): # a bead right round a face of a box: at, size as box() has them; face: '+x', '-y', ...
    i = 'xyz'.index(face[1]); s = 1 if face[0] == '+' else -1; j, k = [q for q in range(3) if q != i]; c = Vector(at); c[i] += s * size[i] / 2; P = []
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)): v = c.copy(); v[j] += a * size[j] / 2; v[k] += b * size[k] / 2; P.append(v)
    return [weld([a, b], r) for a, b in zip(P, P[1:])]
def bolt(at, axis, mat, r=1.1, s=1): return lathe(at, [(r * 1.6, 0), (r * 1.6, .25 * s), (r, .25 * s), (r, 1.1 * s)], mat, axis, 6, .4)
ENDS = [] # (object, points round): both ends of every rod, pipe and cable, for pipes.py
def tube(pts, r, mat, n=8): # a bent rod or cable
    p = [Vector(q) for q in pts]; V, F, u = [], [], None
    if LOOK == 'real' and n > 5 or r < .6: n = max(n, 9); p = eased(p, r)
    for i, q in enumerate(p):
        w = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized(); u = w.orthogonal().normalized() if u is None else (u - w * u.dot(w)).normalized(); v = w.cross(u); V += [q + (u * cos(2 * pi * j / n) + v * sin(2 * pi * j / n)) * r for j in range(n)]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(p) - 1) for j in range(n)] + [tuple(range(n)), tuple(range(len(V) - n, len(V)))]; o = mesh(V, F, mat, .9); ENDS.append((o, n, r)); return o
def eased(p, r): # a pipe is bent over a former, never kinked
    q = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, v = a - b, c - b
        if u.length < 1e-6 or v.length < 1e-6 or u.angle(v) > pi - .42: q.append(b); continue
        k = min(r * 3.2, u.length * .42, v.length * .42); q += arc(b + u.normalized() * k, b, b + v.normalized() * k, 4)
    return q + [p[-1]]
def arc(a, b, c, n=5): a, b, c = map(Vector, (a, b, c)); return [a * (1 - t) ** 2 + b * 2 * t * (1 - t) + c * t * t for t in [i / n for i in range(n + 1)]]

# ---- from parts to models
def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]; len(objs) > 1 and bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name; return o
STRIPE = 9.
def striped(o): # warning stripes are cut into the faces, not drawn on them: an edge of its own stays sharp however near one stands
    me = o.data; mine = [i for i, m in enumerate(me.materials) if m and m.name == 'S_hazard']
    if not any(p.material_index in mine for p in me.polygons): return
    if 'S_hazard2' not in [m.name for m in me.materials if m]: me.materials.append(stuff('hazard2'))
    black = [m.name if m else '' for m in me.materials].index('S_hazard2'); b = bmesh.new(); b.from_mesh(me); way = Vector((1, 1, 1)); F = [f for f in b.faces if f.material_index in mine]; q = [sum(v.co) for f in F for v in f.verts]; w = STRIPE * .01
    for i in range(math.floor(min(q) / w), math.ceil(max(q) / w) + 1): # every half of a period, from a quarter on
        g = [f for f in b.faces if f.material_index in mine]; g = [f for f in g if min(sum(v.co) for v in f.verts) < (i + .5) * w < max(sum(v.co) for v in f.verts)]
        if g: bmesh.ops.bisect_plane(b, geom=g + list({e for f in g for e in f.edges}) + list({v for f in g for v in f.verts}), dist=1e-6, plane_co=way * (i + .5) * w / 3, plane_no=way)
    for f in b.faces:
        if f.material_index in mine and math.floor(sum(f.calc_center_median()) / w - .5) % 2: f.material_index = black
    b.to_mesh(me); b.free()
def unwrap(objs, size=2048): # all of them on one sheet, eight pixels apart (four round each), so that they do not run into each other from afar. FRACTION: as a part of the sheet; the way Blender takes it by itself scales it with the islands, and thousands of bolts then leave nine tenths of the sheet empty
    margin = 4 / size
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: [o.data.uv_layers.remove(u) for u in list(o.data.uv_layers)]; o.data.uv_layers.new(name='UVMap'); o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.0, island_margin=margin, margin_method='FRACTION', scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in objs: # the black stripes lift off the yellow ones, so each is an island with its own border
        dark = {i for i, m in enumerate(o.data.materials) if m and m.name == 'S_hazard2'}; uv = o.data.uv_layers.active.data
        for p in o.data.polygons:
            if p.material_index in dark:
                for i in p.loop_indices: uv[i].uv.x += 3.
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); LOOK == 'real' and spare(objs); bpy.ops.uv.pack_islands(rotate=True, margin=margin, margin_method='FRACTION', shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
SPARE = {'concrete': .3}   # what needs fewer pixels, by the beginning of its name
SCAN = 6.5   # one over the mean of such a photograph
def spare(objs): # a slab of plain concrete needs few pixels, its grain comes from the game: the sheet belongs to the machine
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in objs:
        few = {i: q for i, m in enumerate(o.data.materials) for k, q in SPARE.items() if m and m.name.startswith('S_' + k)}; uv = o.data.uv_layers.active.data
        for p in o.data.polygons:
            if p.material_index in few:
                for i in p.loop_indices: uv[i].uv *= few[p.material_index]
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
def copy(o, m): # a copy moved by a matrix, or mirrored
    c = o.copy(); c.data = o.data.copy(); c.data.transform(m); m.determinant() < 0 and c.data.flip_normals(); sc.collection.objects.link(c); return c
def bake(objs, name, size, out): # their stuffs onto one sheet; what else stands in the scene throws its shade
    if QUICK: size //= 4
    out = Path(out); out.mkdir(parents=True, exist_ok=True); used = {s.material for o in objs for s in o.material_slots}; ims = {}
    for kind in ('Color', 'ORM', 'Normal'):
        if os.environ.get('WW_RESUME') and (out / f'{name}_{kind}.jpg').is_file(): continue   # a bake that was broken off goes on; only with the very same source
        im = ims[kind] = bpy.data.images.new(f'{name}_{kind}', size, size)
        if kind != 'Color': im.colorspace_settings.name = 'Non-Color'
        for m in used:
            t = m.node_tree; base, orm, b, e, o = WIRE[m.name]; n = t.nodes.get('BAKE') or t.nodes.new('ShaderNodeTexImage'); n.name = 'BAKE'; n.image = im; t.nodes.active = n
            if kind == 'Normal': [t.links.remove(k) for k in list(t.links) if k.to_node == b and k.to_socket.name != 'Normal']; t.links.new(b, o.inputs[0])   # the paint has no part in it, and to work it out for nothing took half the time
            else: t.links.new(base if kind == 'Color' else orm, e.inputs[0]); t.links.new(e.outputs[0], o.inputs[0])
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]; T0 = __import__('time').time(); sc.cycles.samples = 2 if kind == 'Color' and os.environ.get('WW_TWICE') else 1   # each point asks a dozen rays by itself
        for i, o in enumerate(objs): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='NORMAL' if kind == 'Normal' else 'EMIT', margin=16, use_clear=i == 0)
        print('BAKED', kind, round(__import__('time').time() - T0, 1), flush=True)
        im.filepath_raw = str(out / f'{name}_{kind}.jpg'); im.file_format = 'JPEG'; sc.render.image_settings.quality = 93; im.save(quality=93)
    return sheet(name, out)
def sheet(name, out): # the surface a model wears when it is done
    m = bpy.data.materials.new('GX_' + name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; l = t.links.new
    def tex(kind): n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(str(Path(out) / f'{name}_{kind}.jpg')); n.image.colorspace_settings.name = 'sRGB' if kind == 'Color' else 'Non-Color'; return n.outputs[0]
    l(tex('Color'), b.inputs['Base Color']); s = t.nodes.new('ShaderNodeSeparateColor'); l(tex('ORM'), s.inputs[0]); l(s.outputs[1], b.inputs['Roughness']); l(s.outputs[2], b.inputs['Metallic']); n = t.nodes.new('ShaderNodeNormalMap'); l(tex('Normal'), n.inputs['Color']); l(n.outputs[0], b.inputs['Normal']); return m
def wear(o, m): o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons)); return o
def light(name, color, strength): # what glows by itself
    if name in made: return made[name]
    m = made[name] = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = strength; return m
def buried(o): # faces that lie inside another body are never seen: away with them, and with their place in the picture
    from mathutils.bvhtree import BVHTree
    b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table(); t = BVHTree.FromBMesh(b); rng = random.Random(3); ways = [Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() for _ in range(9)]; gone = []
    def inside(p, n, up):
        for w in ways:
            w = w if w.dot(n) > 0 else -w; at, m, _, _ = t.ray_cast(p + n * up, w)
            if at is None or m.dot(w) < 0: return False
        return True
    for f in b.faces:
        c = f.calc_center_median(); up = 2e-4 + 1.5 * max(abs((v.co - c).dot(f.normal)) for v in f.verts)   # a twisted face bulges: start above its bulge, or its own body seems to bury it
        if all(inside(p, f.normal, up) for p in [c] + [c + (v.co - c) * k for v in f.verts for k in (.93, .5, .75)]): gone.append(f)
    n = len(gone); bmesh.ops.delete(b, geom=gone, context='FACES'); b.to_mesh(o.data); b.free(); return n
def bring_in(path): # models with a surface of their own, metres, which they keep: not baked, but they throw their shade
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(path)); new = [o for o in bpy.data.objects if o not in old]
    for o in new:
        if o.type != 'MESH': continue
        o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix(); o.data['own'] = 1; o.data.uv_layers[0].name = 'UVMap'; parts.append(o)
    [bpy.data.objects.remove(o) for o in new if o.type != 'MESH']
def glowing(o): # its faces on their cell of the one picture of all that glows (glow.py); each side shows the whole cell, upright
    kind = o.data.materials[0].name.split('.')[0]; x0, y0, w, h = shine_.CELL[kind]; me = o.data; lay = me.uv_layers.new(name='UVMap'); E = .03; whole = [v.co.copy() for v in me.vertices]; mid = sum(whole, Vector()) / len(whole)
    lo = [min(v[i] for v in whole) for i in range(3)]; hi = [max(v[i] for v in whole) for i in range(3)]; round_ = kind in ('GX_Amber', 'GX_LampRed', 'GX_LampGreen')
    big = max(p.area for p in me.polygons); bar_ = {p.index: ([(0, 0), (1, 0), (1, 1), (0, 1)] if len(p.vertices) == 4 and p.area > big * .12 else [(.02, .02)] * len(p.vertices)) for p in me.polygons} if kind == 'GX_Bar' else {}   # hot steel: every side is brightest in its middle, the edges have gone dark
    fade = me.attributes.get('fade'); fade = fade and [d.value for d in fade.data]
    for p in me.polygons:
        n = p.normal; U = Vector((0, 0, 1)).cross(n); U = Vector((0, 1, 0)) if U.length < .3 else U.normalized(); V = n.cross(U).normalized(); q = [(v.dot(U), v.dot(V)) for v in whole]; a, b = [min(k[i] for k in q) for i in (0, 1)], [max(k[i] for k in q) for i in (0, 1)]
        for i in p.loop_indices:
            c = whole[me.loops[i].vertex_index]; u, v = ((c.dot(d) - a[j]) / max(b[j] - a[j], 1e-6) for j, d in enumerate((U, V)))
            if kind == 'GX_Bar': u, v = bar_[p.index][list(p.loop_indices).index(i)]
            if round_: u, v = .5, (c.z - lo[2]) / max(hi[2] - lo[2], 1e-6)
            if kind in ('GX_Plasma', 'GX_Heat') and max(hi[0] - lo[0], hi[1] - lo[1]) > .8: u, v = abs(math.atan2(c.y - mid.y, c.x - mid.x) * 1.5 / pi % 1 * 2 - 1), (c.z - lo[2]) / max(hi[2] - lo[2], 1e-6)   # round the ring and back, no seam
            if fade: u, v = .5, 1 - fade[me.loops[i].vertex_index]   # bright where it starts, nothing where it ends
            u, v = E + u * (1 - 2 * E), E + v * (1 - 2 * E); lay.data[i].uv = ((x0 + u * w) / shine_.N, 1 - (y0 + (1 - v) * h) / shine_.N)
def glow_skin(out):
    if 'Glow!' in made: return made['Glow!']
    path = Path(out) / 'Glow_Color.jpg'; shine_.draw(path); m = made['Glow!'] = bpy.data.materials.new('GX_Glow'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(str(path)); t.links.new(n.outputs[0], b.inputs['Base Color']); t.links.new(n.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = shine_.STRENGTH; b.inputs['Roughness'].default_value = .26; return m
MOVING = set() # bodies that travel in the game or the film (bigworks.py fills it): what they hold may hang in the air
def settle(name): # nothing hangs in the air: what touches nothing is set against its neighbour if a finger would fit between them, and held by a bracket if more
    from mathutils.bvhtree import BVHTree
    def body(p): a = p.data.attributes.get('body'); return a.data[0].value if a and len(a.data) else 0
    P = [p for p in parts if len(p.data.polygons) and body(p) not in MOVING]; T = []; NEAR = .004
    def take(p):
        V = [p.matrix_world @ v.co for v in p.data.vertices]; return BVHTree.FromPolygons(V, [tuple(f.vertices) for f in p.data.polygons]), V, [min(v[i] for v in V) - NEAR for i in range(3)], [max(v[i] for v in V) + NEAR for i in range(3)]
    T = [take(p) for p in P]; up = list(range(len(P)))
    def root(i):
        while up[i] != i: up[i] = up[up[i]]; i = up[i]
        return i
    def touch(a, b):
        if T[a][0].overlap(T[b][0]): return True
        for s, t in ((a, b), (b, a)):
            tree, _, lo, hi = T[t]; inside = [v for v in T[s][1] if all(lo[i] <= v[i] <= hi[i] for i in range(3))]
            if any(tree.find_nearest(v, NEAR)[0] is not None for v in inside): return True
            if inside and len(inside) == len(T[s][1]): # wholly within the other
                q, n = tree.find_nearest(inside[0])[:2]
                if (inside[0] - q).dot(n) < 0: return True
        return False
    order = sorted(range(len(P)), key=lambda i: T[i][2][0])
    for k, i in enumerate(order):
        for j in order[k + 1:]:
            if T[j][2][0] > T[i][3][0]: break
            if root(i) != root(j) and all(T[i][2][c] <= T[j][3][c] and T[j][2][c] <= T[i][3][c] for c in (1, 2)) and touch(i, j): up[root(i)] = root(j)
    sets = {}; [sets.setdefault(root(i), []).append(i) for i in range(len(P))]; sets = sorted(sets.values(), key=len); held = set(sets.pop()) if sets else set(); moved = braced = 0
    while sets: # the nearest first, so that what hangs on a hanging thing follows it
        best = None
        for c in sets:
            for i in c:
                for j in held:
                    lim = best[0] if best else .6
                    if any(T[i][2][k] - T[j][3][k] > lim or T[j][2][k] - T[i][3][k] > lim for k in range(3)): continue
                    for s, t, sign in ((i, j, 1), (j, i, -1)):
                        lo, hi = T[t][2], T[t][3]
                        for v in T[s][1]:
                            if any(lo[k] - v[k] > lim or v[k] - hi[k] > lim for k in range(3)): continue
                            q = T[t][0].find_nearest(v, lim)[0]
                            if q is not None and (best is None or (q - v).length < best[0]): best = (max((q - v).length, 1e-5), (q - v) * sign, v.copy() if sign > 0 else q.copy(), c); lim = best[0]
        if not best: print(f'{name}: {len(sets)} pieces hang more than 60 cm from the rest'); break
        gap, way, at, c = best; sets.remove(c); held.update(c)
        flat = sorted(max(T[i][3][k] for i in c) - min(T[i][2][k] for i in c) - 2 * NEAR for k in range(3))
        if gap < .012 and flat[0] < .015 and flat[1] > 4 * flat[0]: continue # a sign or a title before a sheet that bows: pushed on, the sheet would swallow it
        if gap < .025 and len(c) < len(P) / 4:
            for i in c: P[i].data.transform(P[i].matrix_world.inverted() @ Matrix.Translation(way * (1 + .0008 / gap)) @ P[i].matrix_world); T[i] = take(P[i])
            moved += 1
        else:
            n = way.normalized(); k = len(parts); strut((at - n * .006) * 100, (at + way + n * .006) * 100, sq(2.2), stuff('dark'), (1, 0, 0) if abs(n.z) > .7 else (0, 0, 1)); braced += 1; b = body(P[c[0]])
            if b: [q.data.attributes.new('body', 'INT', 'FACE').data.foreach_set('value', [b] * len(q.data.polygons)) for q in parts[k:]]
            print(f'{name}: a bracket of {gap * 100:.1f} cm at {[round(x * 100) for x in at]} for {P[c[0]].data.materials[0].name}')
    print(f'{name}: {moved} pieces were set down, {braced} got a bracket')
def one(name, out, size=2048): # all parts since the last model, as one with one skin; what glows keeps its own
    LOOK == 'real' and name not in ('SkinPlate', 'Tower', 'DronePort', 'LiftSeg') and settle(name)
    rng = random.Random(7)
    own = [p for p in parts if p.data.get('own')]; parts[:] = [p for p in parts if p not in own]; LOOK == 'real' and [grain(p) for p in own]
    for p in parts: # two faces in one plane bake each other black: every part grows by its own hair's breadth, at most half a millimetre
        lo, hi = (Vector([f(v.co[i] for v in p.data.vertices) for i in range(3)]) for f in (min, max)); c = (lo + hi) / 2; g = rng.uniform(.00005, .0005); k = [1 + 2 * g / max(h - l, .01) for l, h in zip(lo, hi)]; p.data.transform(Matrix.Translation(c) @ Matrix.Diagonal((*k, 1)) @ Matrix.Translation(-c))
    stands = name not in ('SkinPlate', 'Drill', 'Beam', 'Rotor', 'Grab', 'Blades', 'LiftSeg', 'LiftHead', 'LiftFoot', 'Drone', 'OilCrank', 'OilArms', 'OilRod', 'AsmTurret', 'AsmUpper', 'AsmFore', 'AsmHand', 'Platform', 'Ramp', 'Column', 'ColumnHead', 'ColumnFoot'); [setattr(m.node_tree.nodes['GROUND'].outputs[0], 'default_value', float(stands)) for m in made.values() if m.node_tree.nodes.get('GROUND')]
    glow = [p for p in parts if p.data.materials[0].name.startswith('GX_')]; dull = [p for p in parts if p not in glow]; parts.clear(); o = join(dull, 'GX_' + name); n = buried(o); striped(o); unwrap([o], size); LOOK == 'real' and (weighted(o), grain(o)); m = bake([o], name, size, out)
    for g in glow: LOOK == 'real' and grain(g); glowing(g); wear(g, glow_skin(out))
    wear(o, m); o = join([o] + glow + own, 'GX_' + name); print(f'{name}: {n} faces were buried'); tell(o); o.hide_render = True; o.hide_set(True); return o
def tell(o):
    b = [Vector(c) * 100 for c in o.bound_box]; lo, hi = ([f(p[i] for p in b) for i in range(3)] for f in (min, max)); o.data.calc_loop_triangles(); print(f'WW {o.name[3:]}: {len(o.data.loop_triangles)} triangles, {" x ".join(f"{hi[i] - lo[i]:.0f}" for i in range(3))} cm, z {lo[2]:.1f} to {hi[2]:.1f}, {len(o.material_slots)} surfaces', flush=True)
def send(objs, path):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_vertex_color='ACTIVE' if LOOK == 'real' else 'MATERIAL', export_image_format='JPEG', export_jpeg_quality=93)
