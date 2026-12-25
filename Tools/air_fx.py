"""What hangs, burns and splashes in the air: M_DustPuff (dust, smoke, steam, breath), M_Flame (the camp fire) M_Drop (thrown water), M_Undone and M_Made (what is taken down, what is built).
Needs nothing but the editor; imports nothing:
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/air_fx.py -unattended -RenderOffscreen -nosound
Run it after mud_dust_fx or camp_import has made the project from nothing; both leave these materials to this script."""
import unreal as u
from pathlib import Path
lib, eal, tools = u.MaterialEditingLibrary, u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
P, KIND = u.MaterialProperty, u.CustomMaterialOutputType

# A puff is looked through, not at: four steps along the ray from where it enters the ball to where it leaves, through billows that turn and come
# apart with age. Three sines to a sample, so it costs little more than the smooth ball it was.
PUFF = '''float3 n=normalize(N), v=normalize(V); float f=saturate(dot(n,v)), old=saturate(Age/L), sum=0;
[unroll] for(int k=0;k<4;k++)
{
  float3 p=n-v*(2*f*(k+.5)/4); float r=1-saturate(dot(p,p));
  float3 q=p*2.1+frac(B*.37)*float3(31,17,23)+float3(0,0,-Age*.5);
  float w=dot(sin(q),cos(q.yzx)); q=q*2.03+w*.6+Age*.35; w+=.5*dot(sin(q),cos(q.yzx)); q=q*2.11+w*.5; w+=.25*dot(sin(q),cos(q.yzx));
  sum+=saturate(r*1.35+w*(.6+.25*old)-.2-.45*old);
}
float thick=(1-exp(-sum*f*.8))*smoothstep(.02,.95,f);   // no rim: a ball is never seen
return A*saturate(thick*1.15)*saturate((1-old)*1.6)*saturate(Age*14);'''
# It swells and is carried up and off by the wind, which takes hold of it little by little. The ball stays round: a lump in it would show its rim.
SWELL = '''float a=min(Age,3); return N*G*(1-exp(-a*3.2))+float3(0,0,R*a)+D*(a-(1-exp(-a*1.4))/1.4);'''
# Light from above: the crowns of the billows are paler than their bellies.
SHADE = 'return C*lerp(.72,1.18,saturate(normalize(N).z*.5+.5));'

# Fire: hottest low in the middle, torn into tongues that run upwards, gone in holes at the tip. Seed, given by the game, keeps two fires out of step.
FLAME = '''float h=saturate(P.z/46), t=T+Seed;
float3 q=float3(P.xy*.2,P.z*.11-t*5.2)+Seed; float w=dot(sin(q),cos(q.yzx)); q=q*2.1+w*.7+float3(0,0,-t*2.3); w+=.55*dot(sin(q),cos(q.yzx));
float face=1-pow(saturate((F-.04)/.96),.2);   // how squarely it is looked at: the node's fifth power left a hard rim
float heat=face*(1.05-.2*h)+w*(.2+.26*h);
float body=smoothstep(.2,1.05,heat);
float3 c=lerp(float3(1,.09,.006),float3(1,.36,.05),saturate(heat*1.5-.15)); c=lerp(c,float3(1,.6,.2),saturate(heat*2.2-1.5)*(1-h));
return c*body*(1-.45*h)*Power;'''
LICK = '''float h=saturate(P.z/46), t=T+Seed;
return float3(sin(t*9-P.z*.16)+.6*sin(t*15.7-P.z*.31),cos(t*7.3-P.z*.13)+.6*cos(t*13.1-P.z*.27),1.1*sin(t*13)+1.6*sin(t*5.1))*h*h*4.2;'''

# A thing that is taken down goes dark and is eaten away from the top to the foot; Edge is how near a point is to going. One that was just built
# gets a line of the same light that runs up it once, laid over its own look. Both run from Born by themselves.
WHEN = '''float done=saturate((T-Born)/max(Life,.01)), h=saturate((W.z-Foot)/max(Tall,1)); float3 q=W*.13;
float w=dot(sin(q),cos(q.yzx)); q=q*2.7+w; w+=.5*dot(sin(q),cos(q.yzx));
'''
LEFT = WHEN + 'float left=.08+.86*(1-h)-done*1.16+w*.05;\n'
GONE = LEFT + 'return left;'
EDGE = LEFT + 'return Color*(exp(-max(left,0)*16)*3.2+.05);'
MADE = WHEN + '''float past=done*1.35-h+w*.03; float lit=step(0,past)*(exp(-past*26)*1.6+exp(-past*6)*.35);
float rim=pow(1-saturate(abs(dot(normalize(N),normalize(V)))),2);
return Color*lit*(.55+rim)*smoothstep(0,.2,1-done);'''

def new(path):
    folder, name = path.rsplit('/', 1)
    m = u.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, folder, u.Material, u.MaterialFactoryNew())
    lib.delete_all_material_expressions(m)
    return m
def node(m, cls, x, y, **props):
    e = lib.create_material_expression(m, cls, x, y)
    for k, v in props.items(): e.set_editor_property(k, v)
    return e
def custom(m, code, pins, kind, x, y):
    e = node(m, u.MaterialExpressionCustom, x, y, code=code, output_type=kind); ins = []
    for k in pins: i = u.CustomInput(); i.set_editor_property('input_name', k); ins.append(i)
    e.set_editor_property('inputs', ins)
    for k, (source, out) in pins.items(): assert lib.connect_material_expressions(source, out, e, k), k
    return e
def number(m, name, value, y): return node(m, u.MaterialExpressionScalarParameter, -1400, y, parameter_name=name, default_value=value), ''
def done(m, *wires):
    for source, out, to in wires: assert lib.connect_material_property(source, out, to), to
    lib.recompile_material(m); assert eal.save_loaded_asset(m, False), m.get_name(); u.log_warning(f'WW air {m.get_name()}')

def dust():
    d = new('/Game/Props/FX/M_DustPuff')
    d.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT)
    d.set_editor_property('translucency_lighting_mode', u.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    # Born is the world time it was made (set by the game) and gives every puff its own billows; Rise, cm a second; Drift, the wind
    born, life, rise, grow = number(d, 'Born', 0., 150), number(d, 'Life', 1.3, 300), number(d, 'Rise', 24., 750), number(d, 'Grow', 55., 450)
    color = node(d, u.MaterialExpressionVectorParameter, -1400, 600, parameter_name='Color', default_value=u.LinearColor(.55, .52, .48, .5))
    drift = node(d, u.MaterialExpressionVectorParameter, -1400, 900, parameter_name='Drift', default_value=u.LinearColor(0, 0, 0, 0))
    age = custom(d, 'return max(T-B,0);', {'T': (node(d, u.MaterialExpressionTime, -1400, 0), ''), 'B': born}, KIND.CMOT_FLOAT1, -1000, 50), ''
    way = node(d, u.MaterialExpressionVertexNormalWS, -1000, -150), ''
    swell = custom(d, SWELL, {'N': way, 'Age': age, 'G': grow, 'R': rise, 'D': (drift, '')}, KIND.CMOT_FLOAT3, -600, 0)
    thin = custom(d, PUFF, {'N': way, 'V': (node(d, u.MaterialExpressionCameraVectorWS, -1000, 500), ''), 'Age': age, 'L': life, 'A': (color, 'A'), 'B': born}, KIND.CMOT_FLOAT1, -600, 400)
    lit = custom(d, SHADE, {'C': (color, ''), 'N': way}, KIND.CMOT_FLOAT3, -600, -250)
    soft = node(d, u.MaterialExpressionDepthFade, -300, 400, fade_distance_default=45.)   # no hard line where it meets a trunk or the ground
    assert lib.connect_material_expressions(thin, '', soft, 'Opacity')
    done(d, (lit, '', P.MP_BASE_COLOR), (soft, '', P.MP_OPACITY), (swell, '', P.MP_WORLD_POSITION_OFFSET), (node(d, u.MaterialExpressionConstant, -600, 700, r=1.), '', P.MP_ROUGHNESS))

def flame():
    m = new('/Game/Genesis/M_Flame')
    m.set_editor_property('blend_mode', u.BlendMode.BLEND_ADDITIVE); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property('two_sided', True)
    at, clock, seed = (node(m, u.MaterialExpressionLocalPosition, -900, 0), ''), (node(m, u.MaterialExpressionTime, -900, 500), ''), number(m, 'Seed', 0., 650)
    light = custom(m, FLAME, {'P': at, 'F': (node(m, u.MaterialExpressionFresnel, -900, 200), ''), 'Power': number(m, 'Power', 6., 300), 'T': clock, 'Seed': seed}, KIND.CMOT_FLOAT3, -500, 0)
    lick = custom(m, LICK, {'P': at, 'T': clock, 'Seed': seed}, KIND.CMOT_FLOAT3, -500, 400)
    done(m, (light, '', P.MP_EMISSIVE_COLOR), (lick, '', P.MP_WORLD_POSITION_OFFSET))

def drop():
    m = new('/Game/Props/FX/M_Drop')
    m.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property('translucency_lighting_mode', u.TranslucencyLightingMode.TLM_SURFACE)
    color = node(m, u.MaterialExpressionVectorParameter, -600, 0, parameter_name='Color', default_value=u.LinearColor(.62, .72, .76, .6))
    done(m, (color, '', P.MP_BASE_COLOR), (color, 'A', P.MP_OPACITY), (node(m, u.MaterialExpressionConstant, -600, 300, r=.08), '', P.MP_ROUGHNESS))

def timed(m):
    m.set_editor_property('used_with_spline_meshes', True)   # belts, pipes and wires go the same way
    place = custom(m, 'return WSDemote(W);', {'W': (node(m, u.MaterialExpressionWorldPosition, -1200, -200), '')}, KIND.CMOT_FLOAT3, -900, -200)
    pins = {'W': (place, ''), 'T': (node(m, u.MaterialExpressionTime, -900, 0), ''), 'Born': number(m, 'Born', 0., 300), 'Life': number(m, 'Life', .6, 400), 'Foot': number(m, 'Foot', 0., 500), 'Tall': number(m, 'Tall', 100., 600)}
    return pins, {'Color': (node(m, u.MaterialExpressionVectorParameter, -1400, 700, parameter_name='Color', default_value=u.LinearColor(1, .36, .11, 1)), '')}
def bright(m, look):   # as bright by day as at night (hologram.py does the same)
    eye = node(m, u.MaterialExpressionEyeAdaptationInverse, -200, 0); assert lib.connect_material_expressions(look, '', eye, ''); return eye

def undone():
    m = new('/Game/Genesis/M_Undone')
    m.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED); m.set_editor_property('opacity_mask_clip_value', .0001); m.set_editor_property('two_sided', True); m.set_editor_property('used_with_nanite', True)
    pins, color = timed(m)
    edge, gone = custom(m, EDGE, pins | color, KIND.CMOT_FLOAT3, -500, 0), custom(m, GONE, pins, KIND.CMOT_FLOAT1, -500, 300)
    flat = lambda v, y: node(m, u.MaterialExpressionConstant, -400, y, r=v)
    done(m, (bright(m, edge), '', P.MP_EMISSIVE_COLOR), (gone, '', P.MP_OPACITY_MASK), (flat(.035, 500), '', P.MP_BASE_COLOR), (flat(.9, 600), '', P.MP_METALLIC), (flat(.45, 700), '', P.MP_ROUGHNESS))

def made():
    m = new('/Game/Genesis/M_Made')
    m.set_editor_property('blend_mode', u.BlendMode.BLEND_ADDITIVE); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property('two_sided', False)
    pins, color = timed(m)
    look = custom(m, MADE, pins | color | {'N': (node(m, u.MaterialExpressionPixelNormalWS, -900, 100), ''), 'V': (node(m, u.MaterialExpressionCameraVectorWS, -900, 200), '')}, KIND.CMOT_FLOAT3, -500, 0)
    done(m, (bright(m, look), '', P.MP_EMISSIVE_COLOR))

if __name__ == '__main__':
    dust(); flame(); drop(); undone(); made()
    u.log_warning('WW air done')
