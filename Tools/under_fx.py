"""What the eye sees under the water of the sea and the lakes: /Game/Genesis/Island/M_Under, laid over the finished picture by AWWCharacter::Submerge while the
camera is below the surface. Red goes first and then all is the water's own colour, brighter towards the light and darker the deeper he is; the waves throw a net of
light on the bottom; and from below the surface is a window of sky straight above and a mirror beside it. The sheets of the water are one-sided, so from below
nothing else draws them. Level is where the surface lies (cm), Day the light outside, 0 to 1, Clock the seconds that move it all.
UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/under_fx.py -unattended -RenderOffscreen -nosound [-wwshot=<folder>]
  -wwshot   draws three pictures of it into that folder, with blocks of the engine's own and nothing else, to look at"""
import os, re, sys
import unreal as u
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rain_fx import node, custom, lib, eal, tools, P, KIND

NAME, HOME = 'M_Under', '/Game/Genesis/Island'
LOOK = '''float2 uv=GetDefaultSceneTextureUV(Parameters,14), dv=GetDefaultSceneTextureUV(Parameters,1), at=uv*2.-1.;
float2 off=float2(.0030*sin(at.y*9.+Clock*1.7)+.0020*sin(at.x*13.-Clock*2.3),.0030*sin(at.x*8.+Clock*1.3))*.8;
float3 c=pow(saturate(SceneTextureLookup(ClampSceneTextureUV(uv+off,14),14,false).rgb),2.2), d=-normalize(V);
float seen=SceneTextureLookup(ClampSceneTextureUV(dv+off,1),1,false).r/max(dot(d,ResolvedView.ViewForward),.2);
float own=max(Level-Eye.z,0.)/100., top=(Level-Eye.z)/max(d.z,1e-4); bool up=d.z>1e-3&&top<seen;
float way=(up?top:seen)/100.;   // metres of water before what is seen
float3 there=Eye+d*way*100.; float deep=max(Level-there.z,0.)/100.;
if(!up)   // the net of light on what lies there, sharp in the shallows and gone at twenty metres
{
  float2 q=fmod(abs(there.xy)/520.*6.2831853,6.2831853)-250., i=q; float w=1., t0=Clock*.55;
  [unroll] for(int n=0;n<4;n++)
  {
    float t=t0*(1.-3.5/(n+1.)); i=q+float2(cos(t-i.x)+sin(t+i.y),sin(t-i.y)+cos(t+i.x));
    w+=1./length(float2(q.x/(sin(i.x+t)/.005),q.y/(cos(i.y+t)/.005)));
  }
  w=1.17-pow(w/4.,1.4); w=saturate(pow(abs(w),8.));
  c*=1.+2.6*w*exp(-deep/9.)*smoothstep(.1,.8,deep)*Day*exp(-way/16.);
}
c*=exp(-deep*float3(.11,.03,.022));   // the light has come down through as much of it
float3 mirror=0;
if(up)
{
  float2 s=(Eye.xy+d.xy*top)/100., a=float2(s.x*.83+s.y*.56,s.y*.83-s.x*.56), b=float2(s.x*.34-s.y*.94,s.y*.34+s.x*.94);
  float r=(sin(a.x*1.9+Clock*1.6+.8*sin(b.y*.7))+sin(b.x*2.6-Clock*1.3+.9*sin(a.y*.9))+.7*sin((a.y+b.y)*3.7+Clock*2.4)+.5*sin((a.x*1.3-b.y)*6.3-Clock*3.1))*exp(-way/35.);
  float win=smoothstep(.60,.74,d.z+.045*r), spark=smoothstep(1.3,2.6,r)*exp(-way/18.);
  mirror=float3(.018,.12,.135)*(.75+.18*r)*Day+float3(.12,.19,.19)*spark*Day;
  c=lerp(mirror,c+float3(.05,.16,.17)*Day,win);
}
float3 haze=lerp(float3(.004,.045,.065),float3(.035,.26,.27),smoothstep(-.9,.85,d.z))*Day*exp(-own*.05)+float3(.0006,.0022,.0034);
c=c*exp(-way*float3(.17,.062,.055))+haze*(1.-exp(-way*.085));
return pow(saturate(c),1./2.2);'''

def make():
    path = f'{HOME}/{NAME}'
    m = u.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(NAME, HOME, u.Material, u.MaterialFactoryNew())
    lib.delete_all_material_expressions(m)
    m.set_editor_property('material_domain', u.MaterialDomain.MD_POST_PROCESS)
    where = [n for n in dir(u.BlendableLocation) if n.startswith('BL_') and 'AFTER_TONEMAPPING' in n]; assert where, dir(u.BlendableLocation)
    m.set_editor_property('blendable_location', getattr(u.BlendableLocation, where[0]))
    eye = custom(m, 'return WSDemote(W);', {'W': (node(m, u.MaterialExpressionCameraPositionWS, -1200, 500), '')}, -900, 500, KIND.CMOT_FLOAT3)
    number = lambda name, value, y: (node(m, u.MaterialExpressionScalarParameter, -900, y, parameter_name=name, default_value=value), '')
    look = custom(m, LOOK, {'Picture': (node(m, u.MaterialExpressionSceneTexture, -900, 0, scene_texture_id=u.SceneTextureId.PPI_POST_PROCESS_INPUT0), 'Color'),
        'Depth': (node(m, u.MaterialExpressionSceneTexture, -900, 200, scene_texture_id=u.SceneTextureId.PPI_SCENE_DEPTH), 'Color'),
        'V': (node(m, u.MaterialExpressionCameraVectorWS, -900, 400), ''), 'Eye': (eye, ''),
        'Level': number('Level', 0., 700), 'Day': number('Day', 1., 800), 'Clock': number('Clock', 0., 900)}, -400, 200, KIND.CMOT_FLOAT3, [])
    assert lib.connect_material_property(look, '', P.MP_EMISSIVE_COLOR)
    lib.recompile_material(m); eal.save_loaded_asset(m, False)
    made = lib.get_statistics(m); u.log_warning(f'WW under {made.num_pixel_shader_instructions} instructions'); assert made.num_pixel_shader_instructions > 50, 'M_Under does not compile'
    return m

def signal():   # a lamp's own light on a model that Nanite draws: a game build cannot add the use by itself (Tools/factory_import.py makes it so from now on)
    m = u.load_asset('/Game/Genesis/M_Signal'); assert m
    if not m.get_editor_property('used_with_nanite'): m.set_editor_property('used_with_nanite', True); lib.recompile_material(m); eal.save_loaded_asset(m, False); u.log_warning('WW signal may be on Nanite models now')

def shots(m, folder):
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world(); actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    ball = u.load_asset('/Engine/BasicShapes/Cube')
    for x, y, z, sx, sy, sz in ((0, 0, -700, 200, 200, .2), (900, 330, -500, 1, 1, 5), (1600, 900, -450, 2.5, 2.5, 6), (600, 100, -640, .7, .7, 1.2)):
        a = actors.spawn_actor_from_object(ball, u.Vector(x, y, z)); a.set_actor_scale3d(u.Vector(sx, sy, sz))
    sun = actors.spawn_actor_from_class(u.DirectionalLight, u.Vector(0, 0, 500), u.Rotator(0, -55, 30)); sun.light_component.set_mobility(u.ComponentMobility.MOVABLE); sun.light_component.set_intensity(7.)
    actors.spawn_actor_from_class(u.SkyAtmosphere, u.Vector(0, 0, 0)); sky = actors.spawn_actor_from_class(u.SkyLight, u.Vector(0, 0, 300)); sky.light_component.set_mobility(u.ComponentMobility.MOVABLE); sky.light_component.set_editor_property('real_time_capture', True)
    look = u.MaterialEditingLibrary; mid = u.KismetMaterialLibrary.create_dynamic_material_instance(world, m); mid.set_scalar_parameter_value('Clock', 3.)
    rt = u.RenderingLibrary.create_render_target2d(world, 1280, 720, u.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
    for k, (z, pitch) in enumerate(((-150, -12), (-350, 28), (-560, -20))):
        cam = actors.spawn_actor_from_class(u.SceneCapture2D, u.Vector(-300, 0, z), u.Rotator(0, pitch, 15)); c = cam.capture_component2d
        c.set_editor_property('capture_source', u.SceneCaptureSource.SCS_FINAL_COLOR_LDR); c.set_editor_property('texture_target', rt); c.set_editor_property('fov_angle', 95.); c.set_editor_property('always_persist_rendering_state', True)
        s = c.get_editor_property('post_process_settings'); s.set_editor_property('weighted_blendables', u.WeightedBlendables(array=[u.WeightedBlendable(weight=1., object=mid)])); c.set_editor_property('post_process_settings', s); c.set_editor_property('post_process_blend_weight', 1.)
        for _ in range(12): c.capture_scene()
        u.RenderingLibrary.export_render_target(world, rt, folder, f'under{k}.png')

if __name__ == '__main__':
    made = make(); signal()
    if ask := re.search(r'-wwshot=("?)([^"\s]+)\1', u.SystemLibrary.get_command_line()):
        try: shots(made, ask[2])
        except Exception as e: u.log_warning(f'WW under: no pictures, {e}')
    u.log_warning('WW under ok')
