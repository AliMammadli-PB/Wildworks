"""Rain and snow in the air, the splashes on the ground, and the one number by which every ground knows how wet it is:
/Game/Genesis/MPC_Weather (Wet, set by UGenesisSession::WeatherTick, and Rain: how hard it falls at this moment, for the rings in the puddles), M_Rain, M_Splash; and M_Beam, the ray of the lighthouse (LampTick).
M_Rain is drawn on a small ball round the eye. For each pixel it asks four rings of rain, 1.3 to 15 m away, whether a drop crosses it there, and leaves
out the rings that lie behind what is seen: so rain falls behind a trunk and in front of the wood, and is seen from under a roof. Lit by the light of the place.
UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/rain_fx.py -unattended -RenderOffscreen -nosound"""
import unreal as u
lib, eal, tools, P, KIND = u.MaterialEditingLibrary, u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools(), u.MaterialProperty, u.CustomMaterialOutputType
HOME = '/Game/Genesis'

def weather():
    """The collection; made once, so that the grounds that read it keep their link."""
    path = f'{HOME}/MPC_Weather'; c = u.load_asset(path) if eal.does_asset_exist(path) else None
    def number(name): p = u.CollectionScalarParameter(); p.set_editor_property('parameter_name', name); p.set_editor_property('default_value', 0.); return p
    if c:
        have = list(c.get_editor_property('scalar_parameters'))
        if not any(str(p.get_editor_property('parameter_name')) == 'Rain' for p in have): c.set_editor_property('scalar_parameters', have + [number('Rain')]); eal.save_loaded_asset(c, False)   # those that are there keep their ids
        return c
    c = tools.create_asset('MPC_Weather', HOME, u.MaterialParameterCollection, u.MaterialParameterCollectionFactoryNew())
    c.set_editor_property('scalar_parameters', [number('Wet'), number('Rain')]); eal.save_loaded_asset(c, False)
    return c

def wetness(m, x=400, y=900, what='Wet'):
    """The node that gives a material the weather's wetness, 0 to 1."""
    e = lib.create_material_expression(m, u.MaterialExpressionCollectionParameter, x, y)
    e.set_editor_property('collection', weather()); e.set_editor_property('parameter_name', what)
    return e

RAIN = '''float3 d=-V; float far=SD/max(dot(d,ResolvedView.ViewForward),.2);
float flat_=max(length(d.xy),.08), e=d.z/flat_, az=atan2(d.y,d.x)/6.2831853+.5; float2 h=d.xy/flat_; float a=0;
const float RR[4]={130,300,700,1500}, CELL[4]={4,5.5,10,20}, LEN[4]={22,28,38,54}, GAP[4]={120,130,170,240}, FULL[4]={.36,.36,.34,.32};
[unroll] for(int k=0;k<4;k++)
{
  float r=RR[k], z=e*r, round_=6.2831853*r, seen=step(r*sqrt(1+e*e),far)*(k<2?Near:1);
  float n=floor(round_/CELL[k]*lerp(1,1.25,Snow)), cell=round_/n, lean=dot(Lean,float2(-h.y,h.x))*z/round_;
  float u=(az+lean)*n, i=floor(u); i-=n*floor(i/n);
  float s=frac(sin((i+k*71.3)*12.9898)*43758.5453), s2=frac(s*97.31+.37), s3=frac(s*31.7+.11);
  float fine=max(.055,r*.00085);                                    // never thinner than a pixel, but fainter then
  float v=(z+T*lerp(820+260*s,85+55*s,Snow))/GAP[k]*lerp(1,2.6,Snow)+s2*17, q=frac(v), there=step(frac(sin(floor(v)*7.13+s*311)*437.5),.75);
  float mid=.28+.44*s3+Snow*.2*sin(T*.9+s*40+z*.012), x=abs(frac(u)-mid)*cell;
  float w=saturate(q*GAP[k]/LEN[k]), streak=4*w*(1-w)*saturate(1.35-x/fine)*min(1,.09/fine);
  float2 off=float2(x,(q-.5)*GAP[k]/2.6); float size=max(.3+.32*s2,r*.0014), flake=saturate(1.4-length(off)/size)*min(1,.75/size);
  a+=seen*there*FULL[k]*lerp(streak*2.1,flake*1.9,Snow);
}
return saturate(a)*Amount*(1-smoothstep(.8,.96,abs(d.z)));'''
RING = '''float r=length(UV-.5)*2, t=Age; float rim=.18+.8*sqrt(t);
float ring=exp(-pow((r-rim)/.09,2)), crown=exp(-r*r*18)*saturate(1-t*3);
return saturate(ring*(1-t)*.75+crown)*step(t,1);'''

def new(name):
    path = f'{HOME}/{name}'; m = u.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, HOME, u.Material, u.MaterialFactoryNew())
    lib.delete_all_material_expressions(m)
    for k, v in dict(blend_mode=u.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=u.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL, two_sided=True).items(): m.set_editor_property(k, v)
    return m
def node(m, cls, x, y, **props):
    e = lib.create_material_expression(m, cls, x, y)
    for k, v in props.items(): e.set_editor_property(k, v)
    return e
def custom(m, code, pins, x=-300, y=0):
    c = node(m, u.MaterialExpressionCustom, x, y, code=code, output_type=KIND.CMOT_FLOAT1); ins = []
    for n in pins: i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
    c.set_editor_property('inputs', ins)
    for n, (e, out) in pins.items(): assert lib.connect_material_expressions(e, out, c, n), n
    return c
def finish(m, a, colour):
    assert lib.connect_material_property(node(m, u.MaterialExpressionConstant3Vector, -300, -300, constant=u.LinearColor(*colour, 1)), '', P.MP_BASE_COLOR)
    assert lib.connect_material_property(node(m, u.MaterialExpressionConstant, -300, -200, r=1.), '', P.MP_ROUGHNESS) and lib.connect_material_property(a, '', P.MP_OPACITY)
    lib.recompile_material(m); eal.save_loaded_asset(m, False)

if __name__ == '__main__':
    weather()
    m = new('M_Rain'); m.set_editor_property('disable_depth_test', True)
    number = lambda n, v, y: (node(m, u.MaterialExpressionScalarParameter, -900, y, parameter_name=n, default_value=v), '')
    lean = node(m, u.MaterialExpressionVectorParameter, -1100, 500, parameter_name='Lean', default_value=u.LinearColor(0, 0, 0, 0)); two = node(m, u.MaterialExpressionComponentMask, -900, 500, r=True, g=True, b=False, a=False)
    assert lib.connect_material_expressions(lean, '', two, '')
    finish(m, custom(m, RAIN, {'V': (node(m, u.MaterialExpressionCameraVectorWS, -900, 0), ''), 'SD': (node(m, u.MaterialExpressionSceneDepth, -900, 100), ''), 'T': (node(m, u.MaterialExpressionTime, -900, 200), ''),
        'Amount': number('Amount', 0., 300), 'Near': number('Near', 1., 400), 'Lean': (two, ''), 'Snow': number('Snow', 0., 600)}), (.78, .84, .9))
    m = new('M_Splash'); m.set_editor_property('used_with_instanced_static_meshes', True)
    age = node(m, u.MaterialExpressionPerInstanceCustomData, -900, 200, data_index=0, const_default_value=0.)
    finish(m, custom(m, RING, {'UV': (node(m, u.MaterialExpressionTextureCoordinate, -900, 0), ''), 'Age': (age, '')}), (.8, .86, .9))
    m = new('M_Beam'); m.set_editor_property('blend_mode', u.BlendMode.BLEND_ADDITIVE); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property('two_sided', False)
    far = node(m, u.MaterialExpressionDistance, -900, 300)   # from the lens, the point From
    assert lib.connect_material_expressions(node(m, u.MaterialExpressionWorldPosition, -1200, 250), '', far, 'A') and lib.connect_material_expressions(node(m, u.MaterialExpressionVectorParameter, -1200, 400, parameter_name='From', default_value=u.LinearColor(0, 0, 0, 0)), '', far, 'B')
    a = custom(m, 'float g=saturate(abs(dot(normalize(N),V))), l=1-saturate(D/18000); return Glow*.32*pow(g,1.7)*l*l*saturate(PD/1500);', {'N': (node(m, u.MaterialExpressionVertexNormalWS, -900, 0), ''),
        'V': (node(m, u.MaterialExpressionCameraVectorWS, -900, 100), ''), 'D': (far, ''), 'PD': (node(m, u.MaterialExpressionPixelDepth, -900, 500), ''), 'Glow': number('Glow', 1., 600)})
    warm = node(m, u.MaterialExpressionMultiply, 0, -300); assert lib.connect_material_expressions(node(m, u.MaterialExpressionConstant3Vector, -300, -300, constant=u.LinearColor(1, .86, .6, 1)), '', warm, 'A') and lib.connect_material_expressions(a, '', warm, 'B')
    assert lib.connect_material_property(warm, '', P.MP_EMISSIVE_COLOR); lib.recompile_material(m); eal.save_loaded_asset(m, False)
    u.log_warning('WW rain done')
