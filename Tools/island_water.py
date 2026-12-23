"""The water of the island: /Game/Genesis/Island/M_Sea and M_Lake, and the round sheet the sea is drawn on (SM_Sea).
The sea is moved by four waves whose numbers are those of AWWIsland (Waves in WWIsland.cpp): the game asks there how high the water stands, so
whoever changes one changes both. Close to the eye the sheet is as fine as the waves need, far out it is coarse; it goes along with the player.
  before it: python Tools/island_make.py; Tools/vale_stream.py (the foam picture)
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<full path, forward slashes>/Tools/island_water.py -unattended"""
import math, sys
import unreal as u
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from island_ground import DEST, KIND, P, ROOT, ST, TC, bring, custom, eal, lib, link, mask, near, new, node

WAVES = [(3400, 21, -8), (2100, 12, 24), (1300, 7, -37), (760, 3.2, 11)]   # long, high (cm), the way they run (degrees)
SEA = -1400
SUM = 'const float4 L=float4(%s), H=float4(%s), D=radians(float4(%s));' % tuple(','.join(str(w[k]) for w in WAVES) for k in range(3)) + '''
float4 k=6.2831853/L, cx=cos(D), sy=sin(D), ph=(P.x*cx+P.y*sy)*k-sqrt(981*k)*Clock;
float shoal=clamp((128-Shore.SampleLevel(ShoreSampler,P/403200+.5,0).r*255)*4/320,.12,1), rise=shoal*(.5+1.5*Rough);
'''
NORMAL = '''
float2 q=P/100; float2 slope=0;   // the small waves the sheet is too coarse for: a moving picture at three sizes, with the wind
const float3 size=float3(1.7,5.3,17); const float3 much=float3(.30,.34,.26);
[unroll] for(int i=0;i<3;i++)
{
  float2 a=q/size[i]+float2(.021,.006)*Clock*(3-i), b=q/(size[i]*1.37)+float2(.013,-.009)*Clock*(3-i)+.37;
  slope+=(UnpackNormalMap(W.SampleGrad(WSampler,a,DX/100/size[i],DY/100/size[i])).xy+UnpackNormalMap(W.SampleGrad(WSampler,b,DX/137/size[i],DY/137/size[i])).xy)*.5*much[i];
}
'''


def body(m, scatter, absorb, phase=.35):
    b = node(m, u.MaterialExpressionSingleLayerWaterMaterialOutput); pins = [str(n) for n in lib.get_material_expression_input_names(b)]
    into = lambda word, a: link(a, b, next(n for n in pins if word in n.lower().replace(' ', '')))
    into('scattering', node(m, u.MaterialExpressionConstant3Vector, constant=u.LinearColor(*scatter, 1))); into('absorption', node(m, u.MaterialExpressionConstant3Vector, constant=u.LinearColor(*absorb, 1)))
    into('phase', node(m, u.MaterialExpressionConstant, r=phase))
def water(name):
    m = new(name, u.Material, u.MaterialFactoryNew()); lib.delete_all_material_expressions(m)
    m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_SINGLE_LAYER_WATER); m.set_editor_property('tangent_space_normal', False)
    try: m.set_editor_property('refraction_method', u.RefractionMode.RM_INDEX_OF_REFRACTION)
    except Exception as e: u.log_warning(f'WWI refraction mode: {e}')
    return m
def pin(a, prop, out=''): assert lib.connect_material_property(a, out, prop), prop
def finish(m, foam):
    pin(link(foam, custom(m, 'return float3(.78,.83,.83)*F;', KIND.CMOT_FLOAT3, ['F']), 'F'), P.MP_BASE_COLOR)
    pin(link(foam, custom(m, 'return F*.95;', KIND.CMOT_FLOAT1, ['F']), 'F'), P.MP_OPACITY)
    pin(node(m, u.MaterialExpressionConstant, r=.255), P.MP_SPECULAR); pin(node(m, u.MaterialExpressionConstant, r=1.333), P.MP_REFRACTION)
    lib.recompile_material(m); eal.save_loaded_asset(m, False); u.log_warning(f'WWI {m.get_name()}: {lib.get_num_material_expressions(m)} nodes')
number = lambda m, name, v: node(m, u.MaterialExpressionScalarParameter, parameter_name=name, default_value=v)


def make():
    waves = u.load_asset('/Engine/EngineMaterials/WaterNormal') or u.load_asset('/Engine/Functions/Engine_MaterialFunctions02/ExampleContent/Textures/water_n')
    foam_tex = u.load_asset('/Game/Genesis/Stream/StreamNoise'); assert waves and foam_tex
    shore_tex = bring(ROOT / 'Art/island/out/shore.png', DEST, TC.TC_BC7, False, wrap=False)
    pic = lambda m, t, k: node(m, u.MaterialExpressionTextureObject, texture=t, sampler_type=k)

    m = water('M_Sea'); clock, rough = number(m, 'Clock', 0.), number(m, 'Rough', .35)
    shore, foam_, w = pic(m, shore_tex, ST.SAMPLERTYPE_LINEAR_COLOR), pic(m, foam_tex, ST.SAMPLERTYPE_MASKS), pic(m, waves, ST.SAMPLERTYPE_NORMAL)
    still = node(m, u.MaterialExpressionWorldPosition, world_position_shader_offset=u.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    down = node(m, u.MaterialExpressionTruncateLWC) if hasattr(u, 'MaterialExpressionTruncateLWC') else custom(m, 'return WSDemote(W);', KIND.CMOT_FLOAT3, ['W'])
    link(still, down, '' if hasattr(u, 'MaterialExpressionTruncateLWC') else 'W'); xy = mask(m, down, 'rg')
    lift = custom(m, SUM + 'return float3(0,0,dot(H*saturate(2-length(UV)*12.3/L),sin(ph))*rise);', KIND.CMOT_FLOAT3, ['P', 'Clock', 'Rough', 'Shore', 'UV'])   # each wave as far out as the sheet has points for it
    for a, n in ((node(m, u.MaterialExpressionTextureCoordinate), 'UV'), (xy, 'P'), (clock, 'Clock'), (rough, 'Rough'), (shore, 'Shore')): link(a, lift, n)
    pin(lift, P.MP_WORLD_POSITION_OFFSET)
    face = custom(m, SUM + NORMAL + '''
float2 g=float2(dot(H*k*cx,cos(ph)),dot(H*k*sy,cos(ph)))*rise;
float calm=saturate((Depth-9000)/60000), wind=.35+.9*Rough;   // far out the picture would only flicker: there the water is rougher instead
slope=slope*wind*lerp(1,.35,calm);
float up=dot(H,sin(ph))/43.2;                                 // -1 in the troughs, 1 where all the crests meet
float3 s=Shore.SampleLevel(ShoreSampler,P/403200+.5,0).rgb; float deep=(128-s.r*255)*4+dot(H,sin(ph))*rise;   // cm of water here
#define WWBED(x,y) Shore.SampleLevel(ShoreSampler,(P+float2(x,y))/403200+.5,0).r
#define WWFOAM(size,go) F.SampleGrad(FSampler,q/size+go*Clock,DX/(100*size),DY/(100*size))
float steep=length(float2(WWBED(400,0)-WWBED(-400,0),WWBED(0,400)-WWBED(0,-400)))*127.5, away=deep/max(steep,1.5);   // the bed's fall, cm a metre; so many metres from the waterline: told by depth alone, a flat shoal was one white sheet
float cloud=WWFOAM(23,0).b, gust=WWFOAM(7,float2(.02,0)).b;
float lace=saturate((WWFOAM(1.3,float2(.013,0)).r*.55+WWFOAM(3.7,float2(0,.02)).r*.45-.12)/.62);
// waves run up the shore one after the other: a thin front that goes in, and torn lace behind it
float run=frac((away+(cloud-.5)*5)/11+Clock*.075+WWFOAM(61,0).b*.8), wash=smoothstep(.02,.10,run)*(1-smoothstep(.10,.62,run));
wash=pow(wash,1.5)*smoothstep(17,3,away)*smoothstep(-1,.6,away);
float rim=smoothstep(1.6,.1,away)*(.5+.35*sin(Clock*.55+cloud*9));
float caps=smoothstep(.86-.3*Rough,1.1,up+(cloud-.5)*.55+(gust-.5)*.5)*saturate(Rough*1.5-.35)*smoothstep(60,320,deep);
float white=max(max(wash*.95,rim*.85),caps*.8)*(1-calm);
Foam=smoothstep(1-white,1.32-white,lace)*saturate(white*4)*saturate(1-Depth/90000);
Shine=lerp(lerp(.05,.2,calm),.7,Foam);
return normalize(float3(-g*1.0-slope,1));''', KIND.CMOT_FLOAT3, ['P', 'Clock', 'Rough', 'Shore', 'W', 'F', 'DX', 'DY', 'Depth'], [('Foam', KIND.CMOT_FLOAT1), ('Shine', KIND.CMOT_FLOAT1)])
    for a, n in ((xy, 'P'), (clock, 'Clock'), (rough, 'Rough'), (shore, 'Shore'), (w, 'W'), (foam_, 'F'), (link(xy, node(m, u.MaterialExpressionDDX)), 'DX'), (link(xy, node(m, u.MaterialExpressionDDY)), 'DY'), (node(m, u.MaterialExpressionPixelDepth), 'Depth')): link(a, face, n)
    first = str(lib.get_material_expression_output_names(face)[0]) if hasattr(lib, 'get_material_expression_output_names') else 'return'
    pin(face, P.MP_NORMAL, first); pin(face, P.MP_ROUGHNESS, 'Shine')
    foam = custom(m, 'return F;', KIND.CMOT_FLOAT1, ['F']); link(face, foam, 'F', 'Foam')
    body(m, (.00016, .00042, .00046), (.0042, .0013, .0011))   # a cold sea, green where it is shallow; by the centimetre
    finish(m, foam)

    m = water('M_Lake'); clock, rough = number(m, 'Clock', 0.), number(m, 'Rough', .35); w, foam_ = pic(m, waves, ST.SAMPLERTYPE_NORMAL), pic(m, foam_tex, ST.SAMPLERTYPE_MASKS)
    xy = mask(m, near(m), 'rg')
    face = custom(m, NORMAL + '''
float puff=F.SampleGrad(FSampler,q/61+float2(.012,.004)*Clock,DX/6100,DY/6100).b, calm=saturate((Depth-6000)/30000);   // breaths of wind cross it
Shine=lerp(.035,.12,calm);
return normalize(float3(-slope*(.06+.42*smoothstep(.35,.75,puff)*(.4+Rough))*lerp(1,.4,calm),1));''', KIND.CMOT_FLOAT3, ['P', 'Clock', 'Rough', 'W', 'F', 'DX', 'DY', 'Depth'], [('Shine', KIND.CMOT_FLOAT1)])
    for a, n in ((xy, 'P'), (clock, 'Clock'), (rough, 'Rough'), (w, 'W'), (foam_, 'F'), (link(xy, node(m, u.MaterialExpressionDDX)), 'DX'), (link(xy, node(m, u.MaterialExpressionDDY)), 'DY'), (node(m, u.MaterialExpressionPixelDepth), 'Depth')): link(a, face, n)
    pin(face, P.MP_NORMAL, first); pin(face, P.MP_ROUGHNESS, 'Shine')
    body(m, (.00022, .00040, .00030), (.0052, .0026, .0036))
    finish(m, node(m, u.MaterialExpressionConstant, r=0.))

    # The sheet: 256 points round, rings a metre apart to 45 m, then each as far from the last as its points are from one another, out to 45 km.
    round_, radii = 256, [0.] + [100. * i for i in range(1, 46)]
    while radii[-1] < 4.5e6: radii.append(radii[-1] * (1 + 2 * math.pi / round_ * (1 if radii[-1] < 3e5 else 3)))
    points, corners = [u.Vector(0, 0, 0)], []
    for r in radii[1:]: points += [u.Vector(r * math.cos(2 * math.pi * i / round_), r * math.sin(2 * math.pi * i / round_), 0) for i in range(round_)]
    at = lambda ring, i: 1 + (ring - 1) * round_ + i % round_
    for i in range(round_): corners += [0, at(1, i), at(1, i + 1)]
    for ring in range(1, len(radii) - 1):
        for i in range(round_): a, b, c, d = at(ring, i), at(ring, i + 1), at(ring + 1, i), at(ring + 1, i + 1); corners += [a, c, b, b, c, d]
    s = u.WWStream.make_sheet(f'{DEST}/SM_Sea', points, [u.Vector2D(p.x / 100, p.y / 100) for p in points], [u.LinearColor(1, 1, 1, 1)] * len(points), corners, u.load_asset(f'{DEST}/M_Sea'), False)
    assert s; eal.save_loaded_asset(s, False); u.log_warning(f'WWI the sea: {len(points)} points, {len(corners) // 3} triangles, {len(radii)} rings')


if __name__ == '__main__': make()
