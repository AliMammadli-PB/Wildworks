import unreal as u
lib=u.MaterialEditingLibrary
eal=u.EditorAssetLibrary
def node(cls,x,y,**args):
    n=lib.create_material_expression(m,cls,x,y)
    n.set_editor_properties(args)
    return n
def save():
    eal.save_loaded_asset(m,False)
for name,opacity,base in [('Preview',.44,[.08,.95,.75]),('River',.77,[.03,.20,.23]),('Drop',.49,[.65,.84,1.])]:
    path='/Game/Genesis/M_'+name
    if eal.does_asset_exist(path):continue
    m=u.AssetToolsHelpers.get_asset_tools().create_asset('M_'+name,'/Game/Genesis',u.Material,u.MaterialFactoryNew())
    m.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    c=node(u.MaterialExpressionVectorParameter,-400,0,parameter_name='Color',default_value=u.LinearColor(*base,1))
    a=node(u.MaterialExpressionConstant,-400,280,r=opacity)
    assert lib.connect_material_property(c,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    assert lib.connect_material_property(a,'',u.MaterialProperty.MP_OPACITY)
    save()
# Always a fresh copy, so a change to the terrain material reaches the Genesis ground too.
for source,copy in [('M_Terrain','M_Soil'),('M_Desert','M_Sand')]:
    if eal.does_asset_exist('/Game/Genesis/'+copy): eal.delete_asset('/Game/Genesis/'+copy)
    m=eal.duplicate_asset('/Game/Props/terrain/Materials/'+source,'/Game/Genesis/'+copy)
    for prop,key in [(u.MaterialProperty.MP_BASE_COLOR,'SoilTint'),(u.MaterialProperty.MP_ROUGHNESS,'Dryness')]:
        before=lib.get_material_property_input_node(m,prop)
        k=node(u.MaterialExpressionScalarParameter,-780,3300,parameter_name=key,default_value=1.)
        mult=node(u.MaterialExpressionMultiply,-600,3300)
        assert lib.connect_material_expressions(before,'',mult,'A')
        assert lib.connect_material_expressions(k,'',mult,'B')
        assert lib.connect_material_property(mult,'',prop)
    save()
# Grass, bushes and the rain field use instanced primitives.
for name in ['/Game/Materials/M_Default','/Game/Materials/M_Default_Wind','/Game/Genesis/M_Drop']:
    m=u.load_asset(name)
    m.set_editor_property('used_with_instanced_static_meshes',True)
    save()
# The river: lit water that mirrors the sky, rebuilt in place so the level keeps its link to it.
m=u.load_asset('/Game/Genesis/M_River')
lib.delete_all_material_expressions(m)
m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT)
m.set_editor_property('translucency_lighting_mode',u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
for prop,value in [(u.MaterialProperty.MP_ROUGHNESS,.04),(u.MaterialProperty.MP_SPECULAR,1.),(u.MaterialProperty.MP_OPACITY,.86)]:
    assert lib.connect_material_property(node(u.MaterialExpressionConstant,-400,200,r=value),'',prop)
c=node(u.MaterialExpressionVectorParameter,-400,0,parameter_name='Color',default_value=u.LinearColor(.012,.05,.045,1))
assert lib.connect_material_property(c,'',u.MaterialProperty.MP_BASE_COLOR)
# Ripples: one of the engine's water normal maps, drifting downstream.
pan=node(u.MaterialExpressionPanner,-900,400,speed_x=.03,speed_y=.008)
uv=node(u.MaterialExpressionTextureCoordinate,-1100,400,u_tiling=6.,v_tiling=6.)
assert lib.connect_material_expressions(uv,'',pan,'Coordinate')
tex=u.load_asset('/Engine/EngineMaterials/WaterNormal') or u.load_asset('/Engine/Functions/Engine_MaterialFunctions02/ExampleContent/Textures/water_n')
if tex:
    n=node(u.MaterialExpressionTextureSample,-650,400,texture=tex,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    assert lib.connect_material_expressions(pan,'',n,'UVs')
    assert lib.connect_material_property(n,'',u.MaterialProperty.MP_NORMAL)
u.log_warning(f'WW river normal {tex}')
lib.recompile_material(m)
save()
