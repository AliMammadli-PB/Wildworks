"""Red leather work gloves for the first-person hands: Poly Haven's leather_red_02 (CC0) on the hand meshes.
Run after hands_import.py. UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=Tools/glove_import.py -unattended"""
import unreal as u
from pathlib import Path
src = Path(__file__).resolve().parents[1] / 'Art/polyhaven/leather_red_02'
tasks = []
for m in ('Diffuse', 'nor_gl', 'arm'):
    t = u.AssetImportTask()
    t.filename, t.destination_path = str(src / f'leather_red_02_{m}.jpg'), '/Game/Genesis/Hands/Textures'
    t.automated = t.replace_existing = t.save = True
    tasks.append(t)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
tex = lambda m: u.load_asset(f'/Game/Genesis/Hands/Textures/leather_red_02_{m}')
tex('nor_gl').set_editor_properties(dict(compression_settings=u.TextureCompressionSettings.TC_NORMALMAP, srgb=False))
tex('arm').set_editor_properties(dict(compression_settings=u.TextureCompressionSettings.TC_MASKS, srgb=False))
for m in ('nor_gl', 'arm'): u.EditorAssetLibrary.save_loaded_asset(tex(m), False)
lib, eal = u.MaterialEditingLibrary, u.EditorAssetLibrary
path = '/Game/Genesis/Hands/Materials/M_Glove'
m = u.load_asset(path) or u.AssetToolsHelpers.get_asset_tools().create_asset('M_Glove', '/Game/Genesis/Hands/Materials', u.Material, u.MaterialFactoryNew())
lib.delete_all_material_expressions(m)
uv = lib.create_material_expression(m, u.MaterialExpressionTextureCoordinate, -900, 0)
uv.set_editor_properties(dict(u_tiling=2.5, v_tiling=2.5))  # the hide's grain at glove scale: the texture is 30 cm of leather
def sample(name, kind, y):
    s = lib.create_material_expression(m, u.MaterialExpressionTextureSample, -600, y)
    s.set_editor_properties(dict(texture=tex(name), sampler_type=kind))
    lib.connect_material_expressions(uv, '', s, 'UVs')
    return s
colour, normal, arm = sample('Diffuse', u.MaterialSamplerType.SAMPLERTYPE_COLOR, 0), sample('nor_gl', u.MaterialSamplerType.SAMPLERTYPE_NORMAL, 300), sample('arm', u.MaterialSamplerType.SAMPLERTYPE_MASKS, 600)
tint = lib.create_material_expression(m, u.MaterialExpressionVectorParameter, -600, -250)
tint.set_editor_properties(dict(parameter_name='Tint', default_value=u.LinearColor(1.25, 0.34, 0.28, 1)))  # the hide is brown; the gloves are red
red = lib.create_material_expression(m, u.MaterialExpressionMultiply, -300, -100)
lib.connect_material_expressions(colour, 'RGB', red, 'A'); lib.connect_material_expressions(tint, '', red, 'B')
assert lib.connect_material_property(red, '', u.MaterialProperty.MP_BASE_COLOR)
assert lib.connect_material_property(normal, 'RGB', u.MaterialProperty.MP_NORMAL)
assert lib.connect_material_property(arm, 'G', u.MaterialProperty.MP_ROUGHNESS)
assert lib.connect_material_property(arm, 'R', u.MaterialProperty.MP_AMBIENT_OCCLUSION)
lib.recompile_material(m)
eal.save_loaded_asset(m, False)
for name in ('GX_Open', 'GX_Grip'):
    mesh = u.load_asset(f'/Game/Genesis/Hands/StaticMeshes/{name}')
    mesh.set_material(0, m)
    eal.save_loaded_asset(mesh, False)
    u.log_warning(f'WW glove on {name}: {mesh.get_material(0).get_name()}')
