"""The heat of metal fresh from the mould, /Game/Genesis/M_Heat (UGenesisSession::Ride): a thin shell of light over the cold bar, from orange through dark red
to nothing as Heat falls from .62 to 0. At its hottest the same colour as the bars in the mould (ramp in Art/blender/glow.py), so that nothing jumps when one takes the other's place.
UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/heat.py -unattended -RenderOffscreen -nosound"""
import os, sys
import unreal as u
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rain_fx import new, node, custom, lib, eal, P, KIND

m = new('M_Heat')
m.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property('two_sided', False)
try: m.set_editor_property('output_translucent_velocity', True)   # it rides on a belt
except Exception as e: u.log_warning(f'WW heat velocity: {e}')
def scale(y):   # the dark skin that comes over it in patches as it cools: the grime of the belts, laid on in the bar's own space
    a, b = node(m, u.MaterialExpressionWorldPosition, -1700, y), node(m, u.MaterialExpressionTransformPosition, -1500, y, transform_source_type=u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD, transform_type=u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    assert lib.connect_material_expressions(a, '', b, ''); t = u.load_asset('/Game/Genesis/Belts/BeltGrime_Mask'); assert t, 'run Tools/works_import.py first'
    c = node(m, u.MaterialExpressionTextureSample, -1100, y, texture=t, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    assert lib.connect_material_expressions(custom(m, 'return L.xz/18+L.y*float2(.041,.023);', {'L': (b, '')}, -1300, y, KIND.CMOT_FLOAT2), '', c, 'UVs'); return c
def view(y): return {'S': (scale(y + 300), 'R'), 'Heat': (node(m, u.MaterialExpressionScalarParameter, -900, y, parameter_name='Heat', default_value=.62), ''), 'N': (node(m, u.MaterialExpressionVertexNormalWS, -900, y + 100), ''), 'V': (node(m, u.MaterialExpressionCameraVectorWS, -900, y + 200), '')}
HOT = 'float k=saturate(Heat/.62*(.55+.45*saturate(dot(normalize(N),V)))); k*=1-.42*(1-smoothstep(.25,.7,S))*saturate((.62-Heat)/.12); float o=.88*saturate(k*2); '   # the sides one sees at a slant are darker, as its edges are in the mould; and hot metal is dark but for its own light, or the sun on the grey bar turns the red to pink
glow = custom(m, HOT + 'return 1.8*k*k*float3(1,.12+.1*k,0)/max(o,.01);', view(0), -400, 0, KIND.CMOT_FLOAT3)   # it begins where the bars in the mould leave off: their picture, decoded, times 3, is 1.7 of red to .3 of green
veil = custom(m, HOT + 'return o;', view(-500), -400, -500, KIND.CMOT_FLOAT1)
to, ray, out = node(m, u.MaterialExpressionSubtract, -900, 400), node(m, u.MaterialExpressionNormalize, -700, 400), node(m, u.MaterialExpressionMultiply, -500, 400, const_b=.4)
for a, b, pin in ((node(m, u.MaterialExpressionCameraPositionWS, -1100, 400), to, 'A'), (node(m, u.MaterialExpressionWorldPosition, -1100, 500), to, 'B'), (to, ray, 'VectorInput'), (ray, out, 'A')):
    assert lib.connect_material_expressions(a, '', b, pin), pin   # 4 mm nearer to the eye than the bar: along its normals the shell would gape at every edge
assert lib.connect_material_property(glow, '', P.MP_EMISSIVE_COLOR) and lib.connect_material_property(veil, '', P.MP_OPACITY) and lib.connect_material_property(out, '', P.MP_WORLD_POSITION_OFFSET)
lib.recompile_material(m); eal.save_loaded_asset(m, False)
u.log_warning('WW heat ok')
