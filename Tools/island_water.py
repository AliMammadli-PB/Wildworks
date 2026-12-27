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
float close=saturate(1.15-Depth/1100);   // ripples a hand wide: without them the water at one's feet was as smooth as oil
if(close>0) slope+=UnpackNormalMap(W.SampleGrad(WSampler,q/.61+float2(-.05,.07)*Clock,DX/61,DY/61)).xy*.16*close;
'''


DROPS = '''
if(Rain>.02) [unroll] for(int r1=0;r1<3;r1++)   // rings where the drops fall; from further off only their shiver is left
{
  float2 g=q/(.24+.11*r1)+r1*.5, c=floor(g); float h=frac(sin(dot(c,float2(12.9898,78.233))+r1*7.1)*43758.5453), t=frac(Clock*1.4+h);
  float2 e=frac(g)-.5-.3*(float2(h,frac(h*57.3))-.5); float r=length(e), f=r-t*.42;
  slope+=e/max(r,.02)*sin(f*70)*exp(-abs(f)*22)*(1-t)*Rain*.42*saturate(1.6-Depth/1600);
}
'''
# The back of a wave, seen low over the water, mirrors what lies under the water: the ray goes down, meets the bed or nothing at all, and would come back brown or black. In nature that back is hidden by the
# wave before it, or mirrors the next one and through it the sky. So no ray goes lower than just over the horizon.
MIRROR = '''if(V.z>0)
{
  float3 ray=reflect(-V,n); float low=.02+.06*saturate(1-V.z*2);
  if(ray.z<low) { ray.z=low+(low-ray.z)*.25; n=normalize(normalize(ray)+V); }
}
return n;'''
# What the bed under the water looks like: h is how deep it lies there, cm. The sun, broken by the waves, draws its net of light on it.
BED = '''
float3 d=-V; float ahead=max(dot(d,ResolvedView.ViewForward),.1), eye=PD/ahead, h=max(0,(SD/ahead-eye)*-d.z);
float2 b=(P+d.xy*(SD/ahead-eye))/100; float lod=clamp(log2(max(eye,1)/500),0,7);
float2 wob=(F.SampleLevel(FSampler,b/7+float2(.01,.014)*Clock,2).rb-.5)*.25;
float net=min(F.SampleLevel(FSampler,(b+wob+float2(.05,.09)*Clock)/1.9,lod).g,F.SampleLevel(FSampler,(b*1.13-wob+float2(-.07,.04)*Clock+.4)/1.9,lod).g);
float sharp=smoothstep(3,40,h)*exp(-h/190)*Sun*saturate(1.3-eye/4500);
Thin=smoothstep(.2,5,h);
return lerp(1,.86+2*net*net+.45*net,sharp);'''
def bed(m, xy, clock, foam_):
    """Light on the bed, and how much of the surface there is: at the waterline it runs out to nothing instead of ending like a sheet of glass."""
    c = custom(m, BED, KIND.CMOT_FLOAT1, ['P', 'V', 'SD', 'PD', 'F', 'Clock', 'Sun'], [('Thin', KIND.CMOT_FLOAT1)])
    for a, i in ((xy, 'P'), (node(m, u.MaterialExpressionCameraVectorWS), 'V'), (node(m, u.MaterialExpressionSceneDepthWithoutWater), 'SD'), (node(m, u.MaterialExpressionPixelDepth), 'PD'), (foam_, 'F'), (clock, 'Clock'), (number(m, 'Sun', 1.), 'Sun')): link(a, c, i)
    thin = custom(m, 'return float2(T*.255,T);', KIND.CMOT_FLOAT2, ['T']); link(c, thin, 'T', 'Thin'); pin(mask(m, thin, 'r'), P.MP_SPECULAR)
    return c

def body(m, scatter, absorb, light, phase=.35, milk=None):   # milk: how much more it scatters here than clear water, an output of that expression
    b = node(m, u.MaterialExpressionSingleLayerWaterMaterialOutput); pins = [str(n) for n in lib.get_material_expression_input_names(b)]
    into = lambda word, a, out='': link(a, b, next(n for n in pins if word in n.lower().replace(' ', '')), out)
    clear = node(m, u.MaterialExpressionConstant3Vector, constant=u.LinearColor(*scatter, 1))
    if milk:
        cloudy = custom(m, 'return S*(1+M);', KIND.CMOT_FLOAT3, ['S', 'M']); link(clear, cloudy, 'S'); link(milk, cloudy, 'M', 'Milk'); clear = cloudy
    into('scattering', clear, first_of(clear) if milk else '')
    into('absorption', node(m, u.MaterialExpressionConstant3Vector, constant=u.LinearColor(*absorb, 1)))
    into('phase', node(m, u.MaterialExpressionConstant, r=phase))
    whole = custom(m, 'return L.xxx;', KIND.CMOT_FLOAT3, ['L']); link(light, whole, 'L', first_of(light)); into('colorscale', whole)
def first_of(c): return str(lib.get_material_expression_output_names(c)[0]) if hasattr(lib, 'get_material_expression_output_names') else 'return'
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
    pin(node(m, u.MaterialExpressionConstant, r=1.16), P.MP_REFRACTION)   # only how far the bed is shifted on the screen; what is mirrored comes from the specular. With water's own 1.333 rain and ripples bent it into marble
    lib.recompile_material(m); eal.save_loaded_asset(m, False); u.log_warning(f'WWI {m.get_name()}: {lib.get_num_material_expressions(m)} nodes')
number = lambda m, name, v: node(m, u.MaterialExpressionScalarParameter, parameter_name=name, default_value=v)


def make():
    waves = u.load_asset('/Engine/EngineMaterials/WaterNormal') or u.load_asset('/Engine/Functions/Engine_MaterialFunctions02/ExampleContent/Textures/water_n')
    foam_tex = u.load_asset('/Game/Genesis/Stream/StreamNoise'); assert waves and foam_tex
    shore_tex = bring(ROOT / 'Art/island/out/shore.png', DEST, TC.TC_GRAYSCALE, False, wrap=False)   # packed, its steps of four centimetres would be lost
    pic = lambda m, t, k: node(m, u.MaterialExpressionTextureObject, texture=t, sampler_type=k)

    m = water('M_Sea'); clock, rough = number(m, 'Clock', 0.), number(m, 'Rough', .35)
    shore, foam_, w = pic(m, shore_tex, ST.SAMPLERTYPE_LINEAR_GRAYSCALE), pic(m, foam_tex, ST.SAMPLERTYPE_MASKS), pic(m, waves, ST.SAMPLERTYPE_NORMAL)
    still = node(m, u.MaterialExpressionWorldPosition, world_position_shader_offset=u.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    down = node(m, u.MaterialExpressionTruncateLWC) if hasattr(u, 'MaterialExpressionTruncateLWC') else custom(m, 'return WSDemote(W);', KIND.CMOT_FLOAT3, ['W'])
    link(still, down, '' if hasattr(u, 'MaterialExpressionTruncateLWC') else 'W'); xy = mask(m, down, 'rg')
    lift = custom(m, SUM + 'return float3(0,0,dot(H*saturate(2-length(UV)*12.3/L),sin(ph))*rise);', KIND.CMOT_FLOAT3, ['P', 'Clock', 'Rough', 'Shore', 'UV'])   # each wave as far out as the sheet has points for it
    for a, n in ((node(m, u.MaterialExpressionTextureCoordinate), 'UV'), (xy, 'P'), (clock, 'Clock'), (rough, 'Rough'), (shore, 'Shore')): link(a, lift, n)
    pin(lift, P.MP_WORLD_POSITION_OFFSET)
    face = custom(m, SUM + NORMAL + DROPS + '''
float2 g=float2(dot(H*k*cx,cos(ph)),dot(H*k*sy,cos(ph)))*rise;
float calm=saturate((Depth-9000)/60000), wind=.35+.9*Rough;   // far out the picture would only flicker: there the water is rougher instead
slope=slope*wind*lerp(1,.35,calm);
float up=dot(H,sin(ph))/43.2;                                 // -1 in the troughs, 1 where all the crests meet
float deep=(128-Shore.SampleLevel(ShoreSampler,P/403200+.5,0).r*255)*4+dot(H,sin(ph))*rise;   // cm of water here
// Where it is shallow the depth is taken from the bed that is seen through the water: that is nought just where the water ends, on every stone and in every bay. The map is good to half a metre at best,
// and its foam ran beside the edge in steps. Only where the map says shallow too, or whoever swims far out would have a white rim
float3 look=-V; float ahead=max(dot(look,ResolvedView.ViewForward),.1), seen=max(0,(SD-Depth)/ahead*-look.z);
deep=lerp(deep,seen,smoothstep(320,140,seen)*smoothstep(520,300,deep)*step(-250,deep));
#define WWBED(x,y) Shore.SampleLevel(ShoreSampler,(P+float2(x,y))/403200+.5,0).r
#define WWFOAM(size,go) F.SampleGrad(FSampler,q/size+go*Clock,DX/(100*size),DY/(100*size))
float steep=length(float2(WWBED(400,0)-WWBED(-400,0),WWBED(0,400)-WWBED(0,-400)))*127.5, away=deep/max(steep,4);   // the bed's fall, cm a metre; so many metres from the waterline: told by depth alone, a flat shoal was one white sheet
float cloud=WWFOAM(23,0).b, gust=WWFOAM(7,float2(.02,0)).b;
float lace=saturate((WWFOAM(1.3,float2(.013,0)).r*.55+WWFOAM(3.7,float2(0,.02)).r*.45-.12)/.62);
// waves run up the shore one after the other: a thin front that goes in, and torn lace behind it
float fine=WWFOAM(.43,float2(.01,.004)).r, torn=saturate((lace*.62+fine*.38-.10)/.72);
float run=frac((away+(cloud-.5)*5)/11+Clock*.075+WWFOAM(61,0).b*.8);
float front=smoothstep(.02,.07,run)*(1-smoothstep(.07,.2,run)), trail=smoothstep(.05,.12,run)*(1-smoothstep(.12,.7,run));
float wash=(front*.86+trail*.62*(1-front))*smoothstep(17,3,away)*smoothstep(-1,.6,away);
wash*=lerp(smoothstep(95,35,steep),1,smoothstep(1.2,.2,away))*lerp(1,smoothstep(.34,.6,gust),smoothstep(1,4,away));   // where the bed falls away nothing breaks before the rock itself; and the further out, the more gaps the front has: it lay there alone, one white thread along the whole coast
float broad=lerp(.5,2.8,smoothstep(.3,.7,cloud*.6+gust*.4)), rim=smoothstep(broad,.1*broad,away)*(.42+.28*sin(Clock*.55+cloud*9));   // here a hand wide, there a few steps
float caps=smoothstep(.86-.3*Rough,1.1,up+(cloud-.5)*.55+(gust-.5)*.5)*saturate(Rough*1.5-.35)*smoothstep(60,320,deep);
float white=max(max(wash,rim),caps*.8)*(1-calm);
// Fresh foam is a thick sheet with holes in it. As it ages the holes grow, and what is left is a thin net one can see the bed through: it used to be as white as the sheet, like cracks drawn with paint.
float fresh=smoothstep(.38,.9,white), pop=close>0?WWFOAM(.17,float2(.006,-.004)).r:.45;
float net=smoothstep(1-white,1.5-white,torn+(pop-.45)*.22*close)*saturate(white*3);
float grain=lerp(.62,saturate(.34+fine*.55+pop*.55),lerp(.5,1,close));
Foam=net*grain*lerp(.34,1,fresh);
// Bubbles beaten under the surface make the water round and behind the foam pale and milky, and a crest with the light in it is lighter than a trough.
Milk=(5*white*smoothstep(.25,.7,lace*.5+gust*.5)+.55*saturate(up)*smoothstep(80,400,deep))*(1-calm);
// From twenty metres on the picture of the lace has run together to one grey, and cut at a height it was all white, with an edge like paint: there it is as thick as the lace is on the whole.
float blur=saturate(log2(max(max(length(DX),length(DY)),.01)/1.2)/4);
Foam=lerp(Foam,.85*white*white*smoothstep(.22,.72,gust*.7+cloud*.3),blur)*saturate(1-Depth/90000);
Shine=lerp(lerp(.05,.2,calm),.7,Foam);
float3 n=normalize(float3(-g-slope,1));
''' + MIRROR, KIND.CMOT_FLOAT3, ['P', 'V', 'SD', 'Clock', 'Rough', 'Shore', 'W', 'F', 'DX', 'DY', 'Depth', 'Rain'], [('Foam', KIND.CMOT_FLOAT1), ('Shine', KIND.CMOT_FLOAT1), ('Milk', KIND.CMOT_FLOAT1)])
    for a, n in ((xy, 'P'), (node(m, u.MaterialExpressionCameraVectorWS), 'V'), (node(m, u.MaterialExpressionSceneDepthWithoutWater), 'SD'), (clock, 'Clock'), (rough, 'Rough'), (shore, 'Shore'), (number(m, 'Rain', 0.), 'Rain'), (w, 'W'), (foam_, 'F'), (link(xy, node(m, u.MaterialExpressionDDX)), 'DX'), (link(xy, node(m, u.MaterialExpressionDDY)), 'DY'), (node(m, u.MaterialExpressionPixelDepth), 'Depth')): link(a, face, n)
    first = first_of(face)
    pin(face, P.MP_NORMAL, first); pin(face, P.MP_ROUGHNESS, 'Shine')
    foam = custom(m, 'return F;', KIND.CMOT_FLOAT1, ['F']); link(face, foam, 'F', 'Foam')
    body(m, (.00009, .00022, .00025), (.0036, .00075, .00055), bed(m, xy, clock, foam_), milk=face)   # by the centimetre. Red goes as in pure water (.35 a metre), green and blue as off a clean rocky coast: the bed is seen five or six metres down, it was three
    finish(m, foam)

    m = water('M_Lake'); clock, rough = number(m, 'Clock', 0.), number(m, 'Rough', .35); w, foam_ = pic(m, waves, ST.SAMPLERTYPE_NORMAL), pic(m, foam_tex, ST.SAMPLERTYPE_MASKS)
    xy = mask(m, near(m), 'rg')
    face = custom(m, NORMAL + 'slope*=.75;' + DROPS + '''
float puff=F.SampleGrad(FSampler,q/61+float2(.012,.004)*Clock,DX/6100,DY/6100).b, calm=saturate((Depth-6000)/30000);   // breaths of wind cross it
Shine=lerp(.03,.12,calm);
float stir=.13+.45*smoothstep(.35,.75,puff)*(.4+Rough); stir=lerp(stir,1,saturate(Rain*1.5)*.6);
float3 n=normalize(float3(-slope*stir*lerp(1,.4,calm),1));
''' + MIRROR, KIND.CMOT_FLOAT3, ['P', 'V', 'Clock', 'Rough', 'W', 'F', 'DX', 'DY', 'Depth', 'Rain'], [('Shine', KIND.CMOT_FLOAT1)])
    for a, n in ((xy, 'P'), (node(m, u.MaterialExpressionCameraVectorWS), 'V'), (clock, 'Clock'), (rough, 'Rough'), (number(m, 'Rain', 0.), 'Rain'), (w, 'W'), (foam_, 'F'), (link(xy, node(m, u.MaterialExpressionDDX)), 'DX'), (link(xy, node(m, u.MaterialExpressionDDY)), 'DY'), (node(m, u.MaterialExpressionPixelDepth), 'Depth')): link(a, face, n)
    pin(face, P.MP_NORMAL, first); pin(face, P.MP_ROUGHNESS, 'Shine')
    body(m, (.00015, .00016, .00011), (.0036, .0025, .0037), bed(m, xy, clock, foam_))   # the stones of the bed are seen three metres down; below that it is green and brown, as a lake in a wood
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
