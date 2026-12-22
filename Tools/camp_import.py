"""Brings Art/genesis/camp (Art/blender/camp.py, Tools/camp_audio.py) into the game: the models in /Game/Genesis/CampKit,
their icons, the fire's sound and its material M_Flame. Needs a renderer:
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/camp_import.py -unattended -RenderOffscreen -nosound
Then run Tools/genesis_catalog.py the same way (it holds what these things cost)."""
import unreal as u
from pathlib import Path
src = Path(__file__).resolve().parents[1] / 'Art/genesis/camp'
lib, tools, eal = u.MaterialEditingLibrary, u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary

def bring(f, where):
    t = u.AssetImportTask()
    t.filename, t.destination_path = str(f), where
    t.automated = t.replace_existing = t.save = True
    tools.import_asset_tasks([t])

bring(src / 'CampKit.glb', '/Game/Genesis')
bring(src / 'Fire.wav', '/Game/Genesis')
for f in sorted(src.glob('Icon_*.png')):
    bring(f, '/Game/Genesis/UI')
    x = u.load_asset('/Game/Genesis/UI/' + f.stem)
    x.set_editor_property('lod_group', u.TextureGroup.TEXTUREGROUP_UI); x.set_editor_property('never_stream', True)
    eal.save_loaded_asset(x, False)

# The flame: light with no surface. Yellow at the foot, red at the tip, thin at the edges, licking upwards.
m = u.load_asset('/Game/Genesis/M_Flame') or tools.create_asset('M_Flame', '/Game/Genesis', u.Material, u.MaterialFactoryNew())
lib.delete_all_material_expressions(m)
m.set_editor_property('blend_mode', u.BlendMode.BLEND_ADDITIVE)
m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property('two_sided', True)
code = lib.create_material_expression(m, u.MaterialExpressionCustom, -500, 0)
code.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT3)
code.set_editor_property('code', 'float h=saturate(P.z/46); float3 c=lerp(float3(1,.42,.09),float3(1,.10,.008),h); return c*pow(saturate(1-F),1.6)*(1-.65*h)*Power;')
move = lib.create_material_expression(m, u.MaterialExpressionCustom, -500, 400)
move.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT3)
move.set_editor_property('code', 'float h=saturate(P.z/46); return float3(sin(T*9-P.z*.16+P.x),cos(T*7.3-P.z*.13+P.y),.8*sin(T*13+P.x*.4))*h*h*5;')
def pin(name):
    i = u.CustomInput(); i.set_editor_property('input_name', name); return i
code.set_editor_property('inputs', [pin('P'), pin('F'), pin('Power')])
move.set_editor_property('inputs', [pin('P'), pin('T')])
at = lib.create_material_expression(m, u.MaterialExpressionLocalPosition, -900, 0)
edge = lib.create_material_expression(m, u.MaterialExpressionFresnel, -900, 200)
power = lib.create_material_expression(m, u.MaterialExpressionScalarParameter, -900, 300)
power.set_editor_property('parameter_name', 'Power'); power.set_editor_property('default_value', 6.)
clock = lib.create_material_expression(m, u.MaterialExpressionTime, -900, 500)
for a, b, name in ((at, code, 'P'), (edge, code, 'F'), (power, code, 'Power'), (at, move, 'P'), (clock, move, 'T')):
    assert lib.connect_material_expressions(a, '', b, name), name
assert lib.connect_material_property(code, '', u.MaterialProperty.MP_EMISSIVE_COLOR)
assert lib.connect_material_property(move, '', u.MaterialProperty.MP_WORLD_POSITION_OFFSET)
lib.recompile_material(m); eal.save_loaded_asset(m, False)

sms = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
for name in ('Campfire', 'Bed', 'Lamp', 'Lantern', 'Flame', 'Seep'):
    mesh = u.load_asset(f'/Game/Genesis/CampKit/StaticMeshes/GX_{name}')
    assert isinstance(mesh, u.StaticMesh), name
    s = sms.get_nanite_settings(mesh)
    if s.enabled: s.enabled = False; sms.set_nanite_settings(mesh, s, apply_changes=True)
    sms.remove_collisions(mesh)
    mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag', u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    if name == 'Flame': mesh.set_material(0, m)
    eal.save_loaded_asset(mesh, False)
    u.log_warning(f'WW camp {name}: {mesh.get_bounds().box_extent}, {mesh.get_num_sections(0)} parts')
u.log_warning('WW camp import done')
