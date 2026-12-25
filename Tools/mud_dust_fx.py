"""Mud and dust, made in the editor (open editor: exec(open(r'<repo>/Tools/mud_dust_fx.py').read()), or headless).
  M_MudPatch  a decal of wet brown mud (Poly Haven brown_mud_02, CC0: Art/polyhaven/brown_mud_02) that fades out at its rim;
              Tools/vale_square.py lays it in the hollow of Fir Vale.
The dust itself, M_DustPuff, is made by Tools/air_fx.py."""
import unreal as u
from pathlib import Path
FX = '/Game/Props/FX'
SRC = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / 'Art/polyhaven/brown_mud_02'
lib, tools, eal = u.MaterialEditingLibrary, u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary

def custom(m, code, kind, names, x, y):
    c = lib.create_material_expression(m, u.MaterialExpressionCustom, x, y)
    c.set_editor_property('code', code); c.set_editor_property('output_type', kind)
    ins = []
    for n in names:
        i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
    c.set_editor_property('inputs', ins)
    return c
def node(m, cls, x, y, **props):
    e = lib.create_material_expression(m, cls, x, y)
    for k, v in props.items(): e.set_editor_property(k, v)
    return e
make = lambda name: u.load_asset(f'{FX}/{name}') or tools.create_asset(name, FX, u.Material, u.MaterialFactoryNew())

tasks = []
for f in sorted(SRC.glob('mud_*.jpg')):
    t = u.AssetImportTask(); t.filename = str(f); t.destination_path = FX
    t.automated = t.replace_existing = t.save = True
    tasks.append(t)
tools.import_asset_tasks(tasks)
nor, rough = u.load_asset(f'{FX}/mud_nor'), u.load_asset(f'{FX}/mud_rough')
nor.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_NORMALMAP); nor.set_editor_property('srgb', False)
rough.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_MASKS); rough.set_editor_property('srgb', False)
for t in (nor, rough): eal.save_loaded_asset(t, False)

m = make('M_MudPatch')
lib.delete_all_material_expressions(m)
m.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT)   # before the domain: a decal cannot be opaque even for a moment
m.set_editor_property('material_domain', u.MaterialDomain.MD_DEFERRED_DECAL)
uv = node(m, u.MaterialExpressionTextureCoordinate, -1200, 0, u_tiling=2.0, v_tiling=2.0)
uv1 = node(m, u.MaterialExpressionTextureCoordinate, -1200, 500)
col = node(m, u.MaterialExpressionTextureSample, -800, -200, texture=u.load_asset(f'{FX}/mud_diff'))
nrm = node(m, u.MaterialExpressionTextureSample, -800, 100, texture=nor, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
rgh = node(m, u.MaterialExpressionTextureSample, -800, 400, texture=rough, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
for t in (col, nrm, rgh): assert lib.connect_material_expressions(uv, '', t, 'UVs')
dark = custom(m, 'return C*float3(.62,.56,.5);', u.CustomMaterialOutputType.CMOT_FLOAT3, ['C'], -400, -200)   # wet earth is darker
wet = custom(m, 'return R*.45+.05;', u.CustomMaterialOutputType.CMOT_FLOAT1, ['R'], -400, 400)                # and shines
# thick in the middle, broken and thin at the rim, so patches run into each other and into the grass
rim = custom(m, 'float r=length(UV-.5)*2; return saturate((1-r)*2.6)*saturate(.55+L*1.4);', u.CustomMaterialOutputType.CMOT_FLOAT1, ['UV', 'L'], -400, 650)
assert lib.connect_material_expressions(col, 'RGB', dark, 'C') and lib.connect_material_expressions(rgh, 'R', wet, 'R')
assert lib.connect_material_expressions(uv1, '', rim, 'UV') and lib.connect_material_expressions(col, 'R', rim, 'L')
assert lib.connect_material_property(dark, '', u.MaterialProperty.MP_BASE_COLOR) and lib.connect_material_property(nrm, 'RGB', u.MaterialProperty.MP_NORMAL)
assert lib.connect_material_property(wet, '', u.MaterialProperty.MP_ROUGHNESS) and lib.connect_material_property(rim, '', u.MaterialProperty.MP_OPACITY)
lib.recompile_material(m); eal.save_loaded_asset(m, False)

FX_RESULT = 'WW mud: M_MudPatch'
u.log_warning(FX_RESULT)
