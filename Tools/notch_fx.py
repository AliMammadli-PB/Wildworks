"""The axe's cut as real geometry. Run headless (Tools are run with UnrealEditor-Cmd -ExecutePythonScript).
  M_Default_Notch  a copy of M_Default that stops drawing a wedge of the trunk (CutAt, CutWay: set per tree by
                   AWWResourceNode::Carve, in the tree's own local space, so the notch stays on a trunk that falls)
  <trunk>_Cut      a twin of every trunk and bark material instance under /Game/Props, on that parent
  M_NotchWood      the fresh pale wood of the two faces that close the wound"""
import unreal as u
lib, tools, eal = u.MaterialEditingLibrary, u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary
SRC, DST, FX = '/Game/Materials/M_Default', '/Game/Materials/M_Default_Notch', '/Game/Props/FX'

def custom(m, code, kind, names, x, y):
    c = lib.create_material_expression(m, u.MaterialExpressionCustom, x, y)
    c.set_editor_property('code', code); c.set_editor_property('output_type', kind)
    ins = []
    for n in names:
        i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
    c.set_editor_property('inputs', ins)
    return c

def local(m, x, y):
    w = lib.create_material_expression(m, u.MaterialExpressionWorldPosition, x - 250, y)
    t = lib.create_material_expression(m, u.MaterialExpressionTransformPosition, x, y)
    t.set_editor_property('transform_source_type', u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
    t.set_editor_property('transform_type', u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    assert lib.connect_material_expressions(w, '', t, '')
    return t

def vec(m, name, x, y, v=(0, 0, 0, 0)):
    p = lib.create_material_expression(m, u.MaterialExpressionVectorParameter, x, y)
    p.set_editor_property('parameter_name', name); p.set_editor_property('default_value', u.LinearColor(*v))
    a = lib.create_material_expression(m, u.MaterialExpressionAppendVector, x + 250, y)   # rgb + a: all four numbers
    assert lib.connect_material_expressions(p, 'RGB', a, 'A') and lib.connect_material_expressions(p, 'A', a, 'B')
    return a

reg = u.AssetRegistryHelpers.get_asset_registry()
for d in reg.get_assets_by_path('/Game/Props', recursive=True):   # start clean: the twins, then their parent
    if str(d.asset_name).endswith('_Cut') and str(d.asset_class_path.asset_name) == 'MaterialInstanceConstant': eal.delete_asset(str(d.package_name))
if eal.does_asset_exist(DST): eal.delete_asset(DST)
eal.duplicate_asset(SRC, DST)
m = u.load_asset(DST)
m.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED)
m.set_editor_property('opacity_mask_clip_value', .5)
m.set_editor_property('two_sided', True)   # with a wedge gone the inside of the trunk can be seen past the faces' edges
mask = custom(m, '''if(W.z<=0)return 1;
float2 q=LP.xy-A.xy;
if(dot(q,q)>A.w*A.w*4)return 1;
float t=dot(q,W.xy)-(A.w-W.z);
if(t<=0)return 1;
return abs(LP.z-A.z)<W.w*t/W.z?-1:1;''', u.CustomMaterialOutputType.CMOT_FLOAT1, ['LP', 'A', 'W'], -900, 1400)
assert lib.connect_material_expressions(local(m, -1300, 1400), '', mask, 'LP')
assert lib.connect_material_expressions(vec(m, 'CutAt', -1500, 1600), '', mask, 'A')
assert lib.connect_material_expressions(vec(m, 'CutWay', -1500, 1850), '', mask, 'W')
assert lib.connect_material_property(mask, '', u.MaterialProperty.MP_OPACITY_MASK)
lib.recompile_material(m); eal.save_loaded_asset(m, False)

twins = 0
for d in reg.get_assets_by_path('/Game/Props', recursive=True):
    name = str(d.asset_name)
    if str(d.asset_class_path.asset_name) != 'MaterialInstanceConstant' or name.endswith('_Cut') or not ('trunk' in name.lower() or 'bark' in name.lower()): continue
    mi = d.get_asset()
    if not mi.get_base_material() or mi.get_base_material().get_path_name() != f'{SRC}.M_Default': continue
    path = str(d.package_name) + '_Cut'
    twin = eal.duplicate_asset(str(d.package_name), path)
    lib.set_material_instance_parent(twin, m)
    o = twin.get_editor_property('base_property_overrides')   # nothing of the original may undo the mask
    was = (o.get_editor_property('override_blend_mode'), o.get_editor_property('override_opacity_mask_clip_value'), o.get_editor_property('opacity_mask_clip_value'))
    for k in ('override_blend_mode', 'override_opacity_mask_clip_value', 'override_two_sided'): o.set_editor_property(k, False)
    twin.set_editor_property('base_property_overrides', o)
    u.log_warning(f'WW notch twin {name}: overrides were blend {was[0]} clip {was[1]} {was[2]}')
    lib.update_material_instance(twin)
    eal.save_loaded_asset(twin, False); twins += 1

wood = u.load_asset(f'{FX}/M_NotchWood') or tools.create_asset('M_NotchWood', FX, u.Material, u.MaterialFactoryNew())
lib.delete_all_material_expressions(wood)
wood.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED); wood.set_editor_property('two_sided', True)
lp, face = local(wood, -1100, 0), vec(wood, 'Face', -1300, 300, (10, 10, 40, 14))
# Face: x the distance from the trunk's axis at the wedge's apex, y how far the face runs outwards, z its width, w the trunk's radius.
inside = custom(wood, 'float d=P.x+(LP.x/100+.5)*P.y; float y=LP.y/100*P.z; return d*d+y*y<P.w*P.w?1:0;', u.CustomMaterialOutputType.CMOT_FLOAT1, ['LP', 'P'], -600, 300)
# Fresh softwood: pale, darker towards the heart, with the fine lines the blade leaves across it.
color = custom(wood, '''float u=LP.x/100+.5;
float grain=.5+.5*sin(LP.y*P.z*.9+sin(LP.x*.37)*2.);
float torn=frac(sin(dot(floor(float2(LP.x*.6,LP.y*P.z*.25)),float2(12.99,78.23)))*43758.55);
float3 c=lerp(float3(.50,.33,.17),float3(.80,.63,.38),saturate(u*1.3));
return c*(.82+.12*grain+.10*torn);''', u.CustomMaterialOutputType.CMOT_FLOAT3, ['LP', 'P'], -600, 0)
for n in (inside, color):
    assert lib.connect_material_expressions(lp, '', n, 'LP') and lib.connect_material_expressions(face, '', n, 'P')
rough = lib.create_material_expression(wood, u.MaterialExpressionConstant, -600, 600); rough.set_editor_property('r', .8)
assert lib.connect_material_property(color, '', u.MaterialProperty.MP_BASE_COLOR) and lib.connect_material_property(inside, '', u.MaterialProperty.MP_OPACITY_MASK)
assert lib.connect_material_property(rough, '', u.MaterialProperty.MP_ROUGHNESS)
lib.recompile_material(wood); eal.save_loaded_asset(wood, False)
u.log_warning(f'WW notch fx: {twins} trunk twins on {DST}')
