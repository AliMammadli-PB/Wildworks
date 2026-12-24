"""The heat of metal fresh from the mould, /Game/Genesis/M_Heat (UGenesisSession::Ride): a thin shell of light over the cold bar, from orange through dark red
to nothing as Heat falls from .62 to 0. The same colours as the bars in the mould (ramp in Art/blender/glow.py), so that nothing jumps when one takes the other's place.
UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/heat.py -unattended -RenderOffscreen -nosound"""
import os, sys
import unreal as u
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rain_fx import new, node, custom, lib, eal, P, KIND

m = new('M_Heat')
m.set_editor_property('blend_mode', u.BlendMode.BLEND_ADDITIVE); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property('two_sided', False)
try: m.set_editor_property('output_translucent_velocity', True)   # it rides on a belt
except Exception as e: u.log_warning(f'WW heat velocity: {e}')
glow = custom(m, 'float h=Heat*(.8+.2*saturate(dot(normalize(N),V))); return 3*saturate(.12+h*1.1)*float3(saturate(h*1.75),pow(saturate(h*1.5-.34),1.35),saturate(h*1.7-1.1));', {   # its edges cool first
    'Heat': (node(m, u.MaterialExpressionScalarParameter, -900, 0, parameter_name='Heat', default_value=.62), ''), 'N': (node(m, u.MaterialExpressionVertexNormalWS, -900, 100), ''), 'V': (node(m, u.MaterialExpressionCameraVectorWS, -900, 200), '')}, -400, 0, KIND.CMOT_FLOAT3)
out = custom(m, 'return N*.15;', {'N': (node(m, u.MaterialExpressionVertexNormalWS, -900, 400), '')}, -400, 400, KIND.CMOT_FLOAT3)   # a hair above the bar's own skin
assert lib.connect_material_property(glow, '', P.MP_EMISSIVE_COLOR) and lib.connect_material_property(out, '', P.MP_WORLD_POSITION_OFFSET)
lib.recompile_material(m); eal.save_loaded_asset(m, False)
u.log_warning('WW heat ok')
