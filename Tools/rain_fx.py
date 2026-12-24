"""Rain and snow in the air, the splashes on the ground, and the one number by which every ground knows how wet it is:
/Game/Genesis/MPC_Weather (Wet, set by UGenesisSession::WeatherTick, and Rain: how hard it falls at this moment, for the rings in the puddles), M_Rain, M_Splash with the drops it throws
up (M_SplashDrops), the water on rocks, trunks and walls (M_WetSkin, M_WetRuns), the prints of the feet (M_PrintDeep, M_PrintShade), the stroke of lightning (M_Bolt); and M_Beam, the ray of the
lighthouse (LampTick).
M_Rain is drawn on a small ball round the eye. For each pixel it asks seven rings of rain, 0.75 to 23 m away, whether a drop crosses it there, and leaves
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

RAIN = '''float3 d=-V;
  float far_=SD/max(dot(d,ResolvedView.ViewForward),.2), flat_=max(length(d.xy),.08), e=d.z/flat_, az=atan2(d.y,d.x)/6.2831853+.5, a=0.; float2 h=d.xy/flat_;
  const float RR[7]={75.,130.,230.,410.,730.,1300.,2300.}, CELL[7]={5.,4.,4.2,5.2,7.,10.,16.}, WIDE[7]={.34,.27,.24,.24,.3,.45,.7}, FULL[7]={.3,.6,.85,.9,.8,.62,.45};
  [unroll] for(int k=0;k<7;k++)
  {
    float kf=float(k), r=RR[k], z=e*r, around=6.2831853*r, seen=saturate((far_-r*sqrt(1.+e*e))/(r*.06)+1.)*(k<5?Near:1.);   // under a roof nothing falls nearer than 13 m: rooms are deep
    float n=floor(around/CELL[k]*lerp(1.,1.25,Snow)), cell=around/n;
    float u=(az+dot(Lean,float2(-h.y,h.x))*z/around)*n+kf*.37, i=floor(u); i-=n*floor(i/n);
    float s=frac(sin((i+kf*71.3)*12.9898)*43758.5453), speed=lerp(780.+330.*s,85.+55.*s,Snow), gap=lerp(74.+7.*kf,48.+15.*kf,Snow);
    float v=(z+T*speed)/gap+s*17.3, no=floor(v), q=v-no;
    float s1=frac(sin(no*7.13+i*3.77+kf*11.9)*4375.85), s2=frac(s1*97.31+.37), s3=frac(s1*31.7+.11), s4=frac(s1*511.3+.7);   // every drop has a place, a length and a brightness of its own
    float px=r*.00075, fine=max(WIDE[k]*(.5+.7*s2),px), len=speed*lerp(.012,.024,s3);   // as long as it falls while the shutter is open
    float x=abs(frac(u)-(.12+.76*s4)-Snow*.12*sin(T*.9+s1*40.+z*.012))*cell;
    float w=(q-.5)*gap/len+.5, streak=smoothstep(0.,.35,w)*smoothstep(1.,.75,w)*exp(-pow(x/fine,2.)*2.2)*min(1.,WIDE[k]*.8/fine);
    float2 off=float2(x,(q-.5)*gap); float size=max(.3+.34*s2,r*.0014), flake=saturate(1.4-length(off)/size)*min(1.,.8/size);
    a+=seen*FULL[k]*lerp(streak*(.3+.9*s3*s3),flake*1.7*step(s3,.8),Snow);
  }
  // what cannot be told apart any more is a veil that thickens with distance, blown past in sheets
  float veil=0.; [unroll] for(int j=0;j<3;j++) {float f=float(j); veil+=.33*(.5+.5*sin(az*6.2831853*(5.+f*4.)+T*(.7+.4*f)+e*(2.+f)+f*2.1));}
  a+=(1.-exp(-max(far_-600.,0.)/5200.))*(.15+.16*veil)*lerp(1.,.7,Snow);
  return saturate(a)*Amount*(1.-smoothstep(.8,.96,abs(d.z)));'''
RING = '''float r=length(UV-.5)*2, t=Age; float rim=.18+.8*sqrt(t);
float ring=exp(-pow((r-rim)/.09,2)), crown=exp(-r*r*18)*saturate(1-t*3);
return saturate(ring*(1-t)*.75+crown)*step(t,1);'''

# The drops a splash throws up, on a small upright card: each flies its own arc from the foot of the card and is gone when it is down again.
CROWN = '''float2 p=float2(UV.x-.5,1-UV.y); float t=saturate(Age), a=0;
[unroll] for(int k=0;k<7;k++)
{
  float s1=frac(sin(k*12.9898+S*43.7)*43758.5453), s2=frac(s1*57.31), s3=frac(s1*193.7);
  float up=1.6+2.2*s2, life=saturate(up/4.0); float2 c=float2((s1-.5)*.95*t,up*t-4.0*t*t); float2 q=(p-c)/float2(1,1.35);
  a+=smoothstep(1,.35,length(q)/(.022+.03*s3))*step(t,life)*step(0,c.y);
}
float wall=exp(-pow((abs(p.x)-.10-.5*t)/.035,2))*smoothstep(.24*(1-t*2.4),0,p.y)*step(t,.4)*(1-t*2.4);
return saturate(a+.7*wall)*step(t,.999);'''
# Everything that stands in the rain: darker and shining where the rain gets at it. N is the face as it is seen, from the depth of the picture.
FACE = 'float3 n=normalize(cross(ddy(R),ddx(R))); if(dot(n,V)<0) n=-n; float gone=length(R.xy);\n'
SKIN = FACE + '''float open_=smoothstep(-.3,.3,n.z)*(1-smoothstep(2900,3900,gone))*(1-Roof*smoothstep(900,500,gone));
float blot=N0.SampleLevel(N0Sampler,P.xy/310+P.z/470,1).b;
return Wet*open_*lerp(.38,.62,blot)*lerp(1,.55,smoothstep(.85,.97,n.z));   // level ground knows by itself how wet it is'''
# Drops that strike it, and threads of water that run down whatever is steep. Gives the normal; Mark is where there is something to see.
RUNS = FACE + '''float2 lean=0; Mark=0; float flat_=smoothstep(.55,.85,n.z);
[branch] if(gone<1500)
{
  float near_=(1-smoothstep(700,1400,gone))*(1-Roof*smoothstep(900,500,gone));
  [unroll] for(int k=0;k<2;k++)   // where it lies level: a small ring for each drop
  {
    float2 g=P.xy/(6.5+3*k)+k*.37, c=floor(g); float h=frac(sin(dot(c,float2(12.9898,78.233))+k*7.1)*43758.5453), t=frac(T*2.1+h*7), pick=step(frac(h*91.7+floor(T*2.1+h*7)*.317),.45);
    float2 q=frac(g)-.5-.4*(float2(h,frac(h*57.3))-.5); float r=length(q), e=r-t*.38, w=pick*exp(-e*e*900)*(1-t)*Rain*flat_*near_;
    lean+=q/max(r,.02)*sin(e*60)*w; Mark=max(Mark,w*.8);
  }
  float u=abs(n.x)>abs(n.y)?P.y:P.x, steep=smoothstep(.8,.45,n.z)*step(-.25,n.z);
  [unroll] for(int j=0;j<2;j++)   // where it is steep: a head that runs, and the wet thread it leaves
  {
    float cell=5.5+3.5*j, s=u/cell+j*.43+(N0.SampleLevel(N0Sampler,float2(P.z/90,j*.3+floor(u/60)*.13),0).b-.5)*.9, i=floor(s), h=frac(sin(i*127.1+j*31.7)*43758.5453);
    float run=(P.z+T*(14+34*h))/(38+30*h)+h*9, q=frac(run), x=(frac(s)-.5)*cell, wide=lerp(.28,.75,pow(1-q,6.));
    float w=step(h,.62)*exp(-pow(x/wide,2))*(pow(1-q,1.6)*.55+pow(1-q,14.))*steep*near_*saturate(Wet*1.6);
    float2 side=abs(n.x)>abs(n.y)?float2(0,1):float2(1,0); lean+=side*x/wide*w*.9; Mark=max(Mark,saturate(w));
  }
}
return normalize(n+float3(lean,0));'''
# A foot in sand, snow or mud: pressed in, with a rim pushed up round it. At is the middle of the sole, Way.xy where it points, Way.z the side the foot is on.
PRINT = FACE + '''float2 q=(P.xy-At.xy)/1.08, f=normalize(Way.xy); float2 p=float2(dot(q,float2(-f.y,f.x))*Way.z, dot(q,f));
float crumb=(N0.SampleLevel(N0Sampler,P.xy/9,0).b-.5)*1.1+(N0.SampleLevel(N0Sampler,P.xy/2.6,0).g-.5)*.5;
float ball=length((p-float2(.3,4.6))/float2(5.,7.6))-1, heel=length((p-float2(-.2,-7.6))/float2(3.7,5.))-1, arch=length((p-float2(.9,-1.5))/float2(3.1,6.))-1;
float d=crumb-log(exp(-7.*ball)+exp(-5.6*heel)+exp(-4.2*arch)+1e-30)/1.4, in_=smoothstep(.7,-1.1,d), rim=exp(-pow((d-1.5)/1.1,2.));
'''
PRESSED = PRINT + '''float h=Deep*(rim*.4-in_*(1+.25*saturate(p.y/8)+.13*sin(p.y*2.7)*smoothstep(-.6,-2,d)));
float3 a=ddx(R), b=ddy(R), r1=cross(b,n), r2=cross(n,a); float det=dot(a,r1);   // the slope of h, read off the picture itself
Mark=saturate(in_+rim*.9)*.95;
return normalize(abs(det)*n-(det<0?-1.:1.)*(ddx(h)*r1+ddy(h)*r2)+n*1e-6);'''
PRINTED = PRINT + 'return in_*Shade;'
BOLT = '''  // One stroke from the cloud (UV.y 0) to the ground (1), with boughs that leave it on the way down and die out.
  float y=UV.y, x=UV.x-.5, a=0.;
  [unroll] for(int b=0;b<6;b++)
  {
    float bf=float(b), from=b==0?0.:.1+.13*bf+.05*frac(sin(bf*3.1+Seed*5.)*91.7), to=b==0?1.:from+.16+.22*frac(sin(bf*7.7+Seed*3.)*57.3);
    float px=0., ph=0., w=1.; float side=frac(sin(bf*12.7+Seed*9.)*43.7)<.5?-1.:1.;
    float yy=clamp(y,from,to), trunk=0.;
    [unroll] for(int o=0;o<7;o++)
    {
      float f=pow(2.,float(o))*3., amp=.10/pow(1.75,float(o)), c0=(b==0?yy:from)*f+Seed*13.7, i0=floor(c0), t0=c0-i0;
      trunk+=amp*(lerp(frac(sin(i0*127.1+float(o)*31.7)*4375.5),frac(sin((i0+1.)*127.1+float(o)*31.7)*4375.5),t0)-.5);
      if(b>0) {float c=(yy-from)*f*1.3+bf*17.3+Seed*7.1, i=floor(c), t=c-i; px+=amp*.55*(lerp(frac(sin(i*269.5+float(o)*18.3)*4375.5),frac(sin((i+1.)*269.5+float(o)*18.3)*4375.5),t)-lerp(frac(sin(floor(bf*17.3+Seed*7.1)*269.5+float(o)*18.3)*4375.5),frac(sin((floor(bf*17.3+Seed*7.1)+1.)*269.5+float(o)*18.3)*4375.5),frac(bf*17.3+Seed*7.1)));}
    }
    float along=(yy-from)/max(to-from,.01), at=trunk+px+(b==0?0.:side*(yy-from)*.62);
    float in_=step(from,y)*step(y,to), wide=(b==0?.0013:.0007*(1.-along))+.0002, dist=abs(x-at);
    a+=in_*(b==0?1.:.5*(1.-along))*(smoothstep(wide*2.,wide*.6,dist)*1.6+.05*exp(-dist*90.)+.012*exp(-dist*18.));
  }
  return Bright*a*smoothstep(0.,.06,y);'''

def new(name):
    path = f'{HOME}/{name}'; m = u.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, HOME, u.Material, u.MaterialFactoryNew())
    lib.delete_all_material_expressions(m)
    for k, v in dict(blend_mode=u.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=u.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL, two_sided=True).items(): m.set_editor_property(k, v)
    return m
def node(m, cls, x, y, **props):
    e = lib.create_material_expression(m, cls, x, y)
    for k, v in props.items(): e.set_editor_property(k, v)
    return e
def custom(m, code, pins, x=-300, y=0, kind=KIND.CMOT_FLOAT1, more=()):
    c = node(m, u.MaterialExpressionCustom, x, y, code=code, output_type=kind); ins, outs = [], []
    for n in more: o = u.CustomOutput(); o.set_editor_property('output_name', n); o.set_editor_property('output_type', KIND.CMOT_FLOAT1); outs.append(o)
    if outs: c.set_editor_property('additional_outputs', outs)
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
        'Amount': number('Amount', 0., 300), 'Near': number('Near', 1., 400), 'Lean': (two, ''), 'Snow': number('Snow', 0., 600)}), (.92, .97, 1.))
    m = new('M_Splash'); m.set_editor_property('used_with_instanced_static_meshes', True)
    age = node(m, u.MaterialExpressionPerInstanceCustomData, -900, 200, data_index=0, const_default_value=0.)
    finish(m, custom(m, RING, {'UV': (node(m, u.MaterialExpressionTextureCoordinate, -900, 0), ''), 'Age': (age, '')}), (.8, .86, .9))
    card = u.WWStream.make_sheet(f'{HOME}/SM_RainCard', [u.Vector(x, 0, z) for x, z in ((-50, 0), (50, 0), (50, 100), (-50, 100))], [u.Vector2D(*q) for q in ((0, 1), (1, 1), (1, 0), (0, 0))], [u.LinearColor(1, 1, 1, 1)] * 4, [0, 1, 2, 0, 2, 3], m, False); assert card   # upright, its foot at 0
    m = new('M_SplashDrops'); m.set_editor_property('used_with_instanced_static_meshes', True); each = lambda k, y: (node(m, u.MaterialExpressionPerInstanceCustomData, -900, y, data_index=k, const_default_value=0.), '')
    finish(m, custom(m, CROWN, {'UV': (node(m, u.MaterialExpressionTextureCoordinate, -900, 0), ''), 'Age': each(0, 200), 'S': each(1, 300)}), (.92, .97, 1.)); eal.save_loaded_asset(card, False)

    # The rain on things: two decals over all that is near the player (UGenesisSession::WeatherTick).
    noise = u.load_asset('/Game/Genesis/Stream/StreamNoise'); assert noise, 'run Tools/vale_stream.py first'
    def decal(name, code, kind, extra, more=(), places=()):
        m = new(name); m.set_editor_property('material_domain', u.MaterialDomain.MD_DEFERRED_DECAL); m.set_editor_property('two_sided', False); m.set_editor_property('tangent_space_normal', False)
        far = node(m, u.MaterialExpressionWorldPosition, -900, 0, world_position_shader_offset=u.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE); place = node(m, u.MaterialExpressionWorldPosition, -1200, 100)
        flat = node(m, u.MaterialExpressionTruncateLWC, -900, 100) if hasattr(u, 'MaterialExpressionTruncateLWC') else custom(m, 'return WSDemote(W);', {'W': (place, '')}, -900, 100, KIND.CMOT_FLOAT3)
        if hasattr(u, 'MaterialExpressionTruncateLWC'): assert lib.connect_material_expressions(place, '', flat, '')
        pins = {'R': (far, ''), 'P': (flat, ''), 'V': (node(m, u.MaterialExpressionCameraVectorWS, -900, 200), ''), 'N0': (node(m, u.MaterialExpressionTextureObject, -900, 300, texture=noise, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS), '')}
        pins |= {n: (node(m, u.MaterialExpressionScalarParameter, -900, 400 + 80 * k, parameter_name=n, default_value=0.), '') for k, n in enumerate(extra)}
        pins |= {n: (node(m, u.MaterialExpressionVectorParameter, -1200, 400 + 160 * k, parameter_name=n, default_value=u.LinearColor(0, 1, 1, 0)), '') for k, n in enumerate(places)}
        if 'T*' in code: pins['T'] = (node(m, u.MaterialExpressionTime, -900, 800), '')
        return m, custom(m, code, pins, -300, 0, kind, more)
    m, a = decal('M_WetSkin', SKIN, KIND.CMOT_FLOAT1, ['Wet', 'Roof'])
    assert lib.connect_material_property(node(m, u.MaterialExpressionConstant3Vector, -300, -300, constant=u.LinearColor(.016, .017, .018, 1)), '', P.MP_BASE_COLOR) and lib.connect_material_property(node(m, u.MaterialExpressionConstant, -300, -200, r=.1), '', P.MP_ROUGHNESS) and lib.connect_material_property(a, '', P.MP_OPACITY)
    lib.recompile_material(m); eal.save_loaded_asset(m, False)
    m, a = decal('M_WetRuns', RUNS, KIND.CMOT_FLOAT3, ['Wet', 'Roof', 'Rain'], ['Mark']); first = str(lib.get_material_expression_output_names(a)[0]) if hasattr(lib, 'get_material_expression_output_names') else 'return'
    assert lib.connect_material_property(a, first, P.MP_NORMAL) and lib.connect_material_property(node(m, u.MaterialExpressionConstant, -300, -200, r=.05), '', P.MP_ROUGHNESS) and lib.connect_material_property(a, 'Mark', P.MP_OPACITY)
    lib.recompile_material(m); eal.save_loaded_asset(m, False)

    m, a = decal('M_PrintDeep', PRESSED, KIND.CMOT_FLOAT3, ['Deep'], ['Mark'], ['At', 'Way'])
    assert lib.connect_material_property(a, first, P.MP_NORMAL) and lib.connect_material_property(a, 'Mark', P.MP_OPACITY); lib.recompile_material(m); eal.save_loaded_asset(m, False)
    m, a = decal('M_PrintShade', PRINTED, KIND.CMOT_FLOAT1, ['Shade'], (), ['At', 'Way'])
    assert lib.connect_material_property(node(m, u.MaterialExpressionVectorParameter, -300, -300, parameter_name='Tone', default_value=u.LinearColor(.2, .13, .07, 1)), '', P.MP_BASE_COLOR) and lib.connect_material_property(a, '', P.MP_OPACITY); lib.recompile_material(m); eal.save_loaded_asset(m, False)

    m = new('M_Bolt'); m.set_editor_property('blend_mode', u.BlendMode.BLEND_ADDITIVE); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT)
    a = custom(m, BOLT, {'UV': (node(m, u.MaterialExpressionTextureCoordinate, -900, 0), ''), 'Seed': number('Seed', 0., 100), 'Bright': number('Bright', 0., 200)})
    blue = node(m, u.MaterialExpressionMultiply, 0, 0); assert lib.connect_material_expressions(node(m, u.MaterialExpressionConstant3Vector, -300, -300, constant=u.LinearColor(.75, .82, 1, 1)), '', blue, 'A') and lib.connect_material_expressions(a, '', blue, 'B')
    assert lib.connect_material_property(blue, '', P.MP_EMISSIVE_COLOR); lib.recompile_material(m); eal.save_loaded_asset(m, False)

    m = new('M_Beam'); m.set_editor_property('blend_mode', u.BlendMode.BLEND_ADDITIVE); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property('two_sided', False)
    far = node(m, u.MaterialExpressionDistance, -900, 300)   # from the lens, the point From
    assert lib.connect_material_expressions(node(m, u.MaterialExpressionWorldPosition, -1200, 250), '', far, 'A') and lib.connect_material_expressions(node(m, u.MaterialExpressionVectorParameter, -1200, 400, parameter_name='From', default_value=u.LinearColor(0, 0, 0, 0)), '', far, 'B')
    a = custom(m, 'float g=saturate(abs(dot(normalize(N),V))), l=1-saturate(D/18000); return Glow*.32*pow(g,1.7)*l*l*saturate(PD/1500);', {'N': (node(m, u.MaterialExpressionVertexNormalWS, -900, 0), ''),
        'V': (node(m, u.MaterialExpressionCameraVectorWS, -900, 100), ''), 'D': (far, ''), 'PD': (node(m, u.MaterialExpressionPixelDepth, -900, 500), ''), 'Glow': number('Glow', 1., 600)})
    warm = node(m, u.MaterialExpressionMultiply, 0, -300); assert lib.connect_material_expressions(node(m, u.MaterialExpressionConstant3Vector, -300, -300, constant=u.LinearColor(1, .86, .6, 1)), '', warm, 'A') and lib.connect_material_expressions(a, '', warm, 'B')
    assert lib.connect_material_property(warm, '', P.MP_EMISSIVE_COLOR); lib.recompile_material(m); eal.save_loaded_asset(m, False)
    u.log_warning('WW rain done')
