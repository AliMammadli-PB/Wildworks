"""The look of a building before it stands, /Game/Genesis/M_Hologram (UGenesisSession::Holo and HoloTint): see-through, but its real shape and the light and
dark of its own picture are seen, with fine bright lines along its edges and boards. Color says how things stand; a plan (Done, 0 to 1) is denser up to
where it has been filled. Only the nearest layer is drawn, so the far sides don't shine through: the parts write custom depth, and by the same depth the
lines are found. The brightness follows the eye of the camera, so it neither glares at night nor pales at noon.
UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/hologram.py -unattended -RenderOffscreen -nosound"""
import os, sys
import unreal as u
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rain_fx import new, node, custom, lib, eal, P, KIND

LOOK = '''float2 at=GetDefaultSceneTextureUV(Parameters,13), px=View.BufferSizeAndInvSize.zw*max(1.,View.ViewSizeAndInvSize.y/1080.);
float front=step(Z,CD.r+2.+Z*.003);   // what lies behind the nearest layer is left out
#define NEARNESS(o) (1./max(SceneTextureLookup(at+px*o,13,false).r,1.))
float c=1./max(CD.r,1.), bent=abs(NEARNESS(float2(1,0))+NEARNESS(float2(-1,0))-2.*c)+abs(NEARNESS(float2(0,1))+NEARNESS(float2(0,-1))-2.*c);   // 0 on anything flat, however it lies
float edge=smoothstep(.0012,.006,bent*Z)*(1.-.6*smoothstep(1500.,6000.,Z));
float3 n=normalize(N); n*=dot(n,V)<0.?-1.:1.;
float rim=pow(1.-saturate(dot(n,V)),3.), light_=.5+.5*saturate(.5+.5*dot(n,normalize(float3(-.35,.25,.9))));
float own=lerp(.55,smoothstep(.12,.6,sqrt(dot(Pic,float3(.3,.59,.11)))),Pictured);
float level=Foot+Tall*Done, full=step(.001,Done)*smoothstep(level+1.,level-1.,W.z), line_=step(.001,Done)*step(Done,.999)*exp(-abs(W.z-level)/1.1);
float ink=saturate(edge+rim*.35+line_+exp(-max(W.z-Foot,0.)/1.6));   // the colour is in the lines, at the rim and at the foot; the faces have only a hint of it
float3 face=lerp(float3(.62,.64,.62),Color,.16+.22*full)*light_*(.1+1.15*own);
float3 look=lerp(face,Color*1.15,ink);
Alpha=front*saturate(lerp(.26,.52,full)+ink*.62);
return look*Bright;'''

if __name__ == '__main__':
    m = new('M_Hologram')
    m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property('used_with_spline_meshes', True)   # a belt that bends wears it too, and a game build cannot add that by itself
    m.set_editor_property('allow_translucent_custom_depth_writes', True)   # or a see-through thing leaves no custom depth
    white = u.load_asset('/Engine/EngineResources/WhiteSquareTexture'); assert white
    def number(name, value, y): return node(m, u.MaterialExpressionScalarParameter, -900, y, parameter_name=name, default_value=value), ''
    depth = node(m, u.MaterialExpressionSceneTexture, -900, 0, scene_texture_id=u.SceneTextureId.PPI_CUSTOM_DEPTH)
    place = custom(m, 'return WSDemote(W);', {'W': (node(m, u.MaterialExpressionWorldPosition, -1200, 200), '')}, -900, 200, KIND.CMOT_FLOAT3)
    look = custom(m, LOOK, {'CD': (depth, 'Color'), 'Z': (node(m, u.MaterialExpressionPixelDepth, -900, 100), ''), 'W': (place, ''),
        'N': (node(m, u.MaterialExpressionPixelNormalWS, -900, 300), ''), 'V': (node(m, u.MaterialExpressionCameraVectorWS, -900, 400), ''),
        'Pic': (node(m, u.MaterialExpressionTextureSampleParameter2D, -900, 500, parameter_name='Picture', texture=white, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR), 'RGB'),
        'Color': (node(m, u.MaterialExpressionVectorParameter, -900, 700, parameter_name='Color', default_value=u.LinearColor(.26, .58, .15, 1)), 'RGB'),
        'Pictured': number('Pictured', 0., 850), 'Done': number('Done', 0., 930), 'Foot': number('Foot', 0., 1010), 'Tall': number('Tall', 100., 1090), 'Bright': number('Bright', .8, 1170)}, -400, 200, KIND.CMOT_FLOAT3, ['Alpha'])
    names = [str(n) for n in lib.get_material_expression_output_names(look)] if hasattr(lib, 'get_material_expression_output_names') else ['return', 'Alpha']
    eye = node(m, u.MaterialExpressionEyeAdaptationInverse, -100, 100)
    assert lib.connect_material_expressions(look, names[0], eye, '')
    assert lib.connect_material_property(eye, '', P.MP_EMISSIVE_COLOR) and lib.connect_material_property(look, 'Alpha', P.MP_OPACITY)
    lib.recompile_material(m); eal.save_loaded_asset(m, False)
    u.log_warning('WW hologram ok')
