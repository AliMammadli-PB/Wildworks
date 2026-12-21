"""Import the jacket, its fabric and the transparent resource atlas into Unreal."""
from pathlib import Path
import unreal as u
src=Path(__file__).resolve().parents[1]/'Art/genesis/field'
dst='/Game/Genesis/Field'
api=u.AssetToolsHelpers.get_asset_tools()
eal=u.EditorAssetLibrary
lib=u.MaterialEditingLibrary
for f in sorted(src.iterdir()):
    if f.suffix not in ('.jpg','.png','.gltf'):continue
    t=u.AssetImportTask()
    t.filename=str(f)
    t.destination_path=dst
    t.automated=t.replace_existing=t.save=True
    api.import_asset_tasks([t])
    u.log_warning('FIELD '+str(t.imported_object_paths))
    if f.suffix=='.gltf':continue
    tex=u.load_asset(dst+'/'+f.stem)
    if f.suffix=='.png':
        tex.set_editor_properties(dict(lod_group=u.TextureGroup.TEXTUREGROUP_UI,never_stream=True,compression_settings=u.TextureCompressionSettings.TC_EDITOR_ICON))
    elif 'nor_dx' in f.name:
        tex.set_editor_properties(dict(srgb=False,compression_settings=u.TextureCompressionSettings.TC_NORMALMAP))
    elif 'rough' in f.name:
        tex.set_editor_properties(dict(srgb=False,compression_settings=u.TextureCompressionSettings.TC_MASKS))
    eal.save_loaded_asset(tex,False)
m=u.load_asset(dst+'/M_Field') if eal.does_asset_exist(dst+'/M_Field') else api.create_asset('M_Field',dst,u.Material,u.MaterialFactoryNew())
lib.delete_all_material_expressions(m)
def sample(k,t,y):
    s=lib.create_material_expression(m,u.MaterialExpressionTextureSample,-680,y)
    s.set_editor_properties(dict(texture=u.load_asset(dst+'/denim_fabric_'+k+'_1k'),sampler_type=t))
    return s
types=u.MaterialSamplerType
base=sample('diff',types.SAMPLERTYPE_COLOR,0)
normal=sample('nor_dx',types.SAMPLERTYPE_NORMAL,340)
rough=sample('rough',types.SAMPLERTYPE_MASKS,680)
tint=lib.create_material_expression(m,u.MaterialExpressionVectorParameter,-680,-220)
tint.set_editor_properties(dict(parameter_name='Tint',default_value=u.LinearColor(.7,.52,.33,1)))
mult=lib.create_material_expression(m,u.MaterialExpressionMultiply,-300,0)
lib.connect_material_expressions(base,'RGB',mult,'A')
lib.connect_material_expressions(tint,'',mult,'B')
mp=u.MaterialProperty
for node,key,prop in [(mult,'',mp.MP_BASE_COLOR),(normal,'RGB',mp.MP_NORMAL),(rough,'R',mp.MP_ROUGHNESS)]:
    assert lib.connect_material_property(node,key,prop)
lib.recompile_material(m)
eal.save_loaded_asset(m,False)
for path in eal.list_assets(dst):
    a=u.load_asset(path)
    if isinstance(a,u.StaticMesh):
        u.log_warning('FIELD mesh '+path+' '+str(a.get_bounds())+' '+str(a.get_num_sections(0)))
        a.set_material(0,m)
        eal.save_loaded_asset(a,False)
