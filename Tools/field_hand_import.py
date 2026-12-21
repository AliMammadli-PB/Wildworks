"""Import the skinned field glove built by field_cuff.py."""
from pathlib import Path
import unreal as u
t=u.AssetImportTask()
t.filename=str(Path(__file__).resolve().parents[1]/'Art/genesis/field/FieldHand.fbx')
t.destination_path='/Game/Genesis/Field/Rig'
t.automated=t.replace_existing=t.save=True
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
for path in u.EditorAssetLibrary.list_assets(t.destination_path):
    x=u.load_asset(path)
    if isinstance(x,u.SkeletalMesh):
        u.log_warning('FIELD glove '+path+' '+str(x.get_bounds()))
        mats=x.materials
        for m in mats:m.material_interface=u.load_asset('/Game/Genesis/Hands/Materials/M_Glove')
        x.set_editor_property('materials',mats)
        u.EditorAssetLibrary.save_loaded_asset(x,False)
# The field glove has a matte finish. Keep the original material intact for old hands.
lib=u.MaterialEditingLibrary
dst='/Game/Genesis/Field'
m=u.load_asset(dst+'/M_Hide') if u.EditorAssetLibrary.does_asset_exist(dst+'/M_Hide') else u.AssetToolsHelpers.get_asset_tools().create_asset('M_Hide',dst,u.Material,u.MaterialFactoryNew())
m.set_editor_property('used_with_skeletal_mesh',True)
lib.delete_all_material_expressions(m)
def expr(cls,x,y):
    return lib.create_material_expression(m,cls,x,y)
uv=expr(u.MaterialExpressionTextureCoordinate,-950,0)
uv.set_editor_properties(dict(u_tiling=2.,v_tiling=2.))
def sample(name,kind,y):
    node=expr(u.MaterialExpressionTextureSample,-680,y)
    node.set_editor_properties(dict(texture=u.load_asset('/Game/Genesis/Hands/Textures/leather_red_02_'+name),sampler_type=kind))
    lib.connect_material_expressions(uv,'',node,'UVs')
    return node
t=u.MaterialSamplerType
base=sample('Diffuse',t.SAMPLERTYPE_COLOR,0)
normal=sample('nor_gl',t.SAMPLERTYPE_NORMAL,325)
mask=sample('arm',t.SAMPLERTYPE_MASKS,655)
tint=expr(u.MaterialExpressionVectorParameter,-670,-225)
tint.set_editor_properties(dict(parameter_name='Tint',default_value=u.LinearColor(.2,.2,.2,1)))
mul=expr(u.MaterialExpressionMultiply,-300,0)
lib.connect_material_expressions(base,'RGB',mul,'A')
lib.connect_material_expressions(tint,'',mul,'B')
rough=expr(u.MaterialExpressionMax,-300,650)
rough.set_editor_property('const_b',.72)
lib.connect_material_expressions(mask,'G',rough,'A')
spec=expr(u.MaterialExpressionConstant,-300,460)
spec.set_editor_property('r',.22)
mp=u.MaterialProperty
for node,key,prop in [(mul,'',mp.MP_BASE_COLOR),(normal,'RGB',mp.MP_NORMAL),(rough,'',mp.MP_ROUGHNESS),(spec,'',mp.MP_SPECULAR),(mask,'R',mp.MP_AMBIENT_OCCLUSION)]:
    assert lib.connect_material_property(node,key,prop)
lib.recompile_material(m)
u.EditorAssetLibrary.save_loaded_asset(m,False)
