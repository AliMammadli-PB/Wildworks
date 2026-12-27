"""The axe's cut as real geometry. Run headless (Tools are run with UnrealEditor-Cmd -ExecutePythonScript).
  M_Default_Notch  a copy of M_Default that stops drawing up to sixteen wedges of the trunk (CutAt0-15, CutWay0-15: set per tree by
                   AWWResourceNode::Carve, in the tree's own local space, so the notch stays on a trunk that falls).
                   Each slants as the blade did (CutLean0-7), and up to sixteen single blows leave a gash of their own (GashAt, GashWay, GashLean).
                   How many of each it takes the number Slants says (AWWResourceNode::Open); it was 1 while there were eight.
                   Keep: 1 draws only what is above KeepAt (the felled trunk), -1 only what is below (the stump).
                   The inside of the bark, seen past the edge of the cut wood, is wood too.
  <trunk>_Cut      a twin of every trunk and bark material instance under /Game/Props and of the found trees, on that parent. The bark of
                   the found trees stands on the glTF importer's Substrate material. A masked copy of that one is taken for solid by
                   UE 5.8 and 5.9 (bCanMaskedBeAssumedOpaque stays set, UE-423070): up to 0.9.3 build 2 nothing was cut out of any
                   GX_ tree, and the whole bare pole stood on after the crown had fallen. So the found trees have a bark of our own
                   (Tools/leaf_skins.py, M_FoundBark), and their twins a masked copy of that; one that stands on anything else still
                   gets M_Default_Notch, with the pictures and numbers of the original handed over.
  M_FoundBark_Notch the same as M_Default_Notch, made from M_FoundBark
  M_CutWood        the bared wood of a stump and of the butt of its trunk: rings, bark at the rim, torn fibres
  M_Gone           draws nothing: the needles and twigs of a tree that is now a stump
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

# The mask's inputs: A, W, L the cuts (place and radius, way and size, slant: two cuts to a parameter); B, V, M the gashes of single blows.
SLOTS = 16   # a multiple of four
KINDS, NAMES = [('A', SLOTS), ('W', SLOTS), ('L', SLOTS // 2), ('B', SLOTS), ('V', SLOTS), ('M', SLOTS // 2)], dict(A='CutAt', W='CutWay', L='CutLean', B='GashAt', V='GashWay', M='GashLean')
reg = u.AssetRegistryHelpers.get_asset_registry()
for d in [*reg.get_assets_by_path('/Game/Props', recursive=True), *reg.get_assets_by_path('/Game/Genesis/Found', recursive=True)]:   # start clean: the twins, then their parent
    if str(d.asset_name).endswith('_Cut') and str(d.asset_class_path.asset_name) == 'MaterialInstanceConstant': eal.delete_asset(str(d.package_name))
def wedges(at, way, lean):   # They are filled from the first on, so four at a time are passed over where there are no more: a tree with one cut pays for one group of each kind.
  # Written out, not a loop over an array: the compiler copied all of it for every pixel. Over the cut a wedge goes only as far as the bark: a bough that
  # grows out of its mouth lost its foot and hung in the air. Under it the trunk is wider. The slant: the rise along x and y, by the blade that made it.
  code = ''
  for i in range(SLOTS):
      a, w, s = f'{at}{i}', f'{way}{i}', f'{lean}{i // 2}.{"zw" if i % 2 else "xy"}'
      if i % 4 == 0: code += f'[branch]if({w}.z>0)\n{{\n'
      code += f'{{float2 q=LP.xy-{a}.xy;float t=dot(q,{w}.xy)-({a}.w-{w}.z);if({w}.z>0&&t>0&&dot(q,q)<={a}.w*{a}.w*(LP.z>{a}.z?1.7:4)&&abs(LP.z-{a}.z-dot(q,{s}))*{w}.z<{w}.w*t)return -1;}}\n'
      if i % 4 == 3: code += '}\n'
  return code
def notched(SRC, DST):
  if eal.does_asset_exist(DST): eal.delete_asset(DST)
  assert eal.duplicate_asset(SRC, DST), SRC
  m = u.load_asset(DST)
  m.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED)
  m.set_editor_property('opacity_mask_clip_value', .5)
  m.set_editor_property('used_with_nanite', True); m.set_editor_property('used_with_voxels', True)   # the found trees are voxels from afar
  m.set_editor_property('two_sided', True)   # with a wedge gone the inside of the trunk can be seen past the faces' edges
  mask = custom(m, 'if(K!=0&&(LP.z-H-dot(LP.xy-KL.zw,KL.xy))*K<0)return -1;\n' + wedges('A', 'W', 'L') + wedges('B', 'V', 'M') + 'return 1;', u.CustomMaterialOutputType.CMOT_FLOAT1, ['LP', 'K', 'H', 'KL'] + [f'{k}{i}' for k, n in KINDS for i in range(n)], -900, 1400)
  keep = lib.create_material_expression(m, u.MaterialExpressionScalarParameter, -1500, 2100)
  keep.set_editor_property('parameter_name', 'Keep'); keep.set_editor_property('default_value', 0.)
  assert lib.connect_material_expressions(keep, '', mask, 'K')
  keepat = lib.create_material_expression(m, u.MaterialExpressionScalarParameter, -1500, 2200)
  keepat.set_editor_property('parameter_name', 'KeepAt'); keepat.set_editor_property('default_value', 0.)
  assert lib.connect_material_expressions(keepat, '', mask, 'H')
  assert lib.connect_material_expressions(local(m, -1300, 1400), '', mask, 'LP')
  for at, (k, n) in enumerate(KINDS):
      for i in range(n): assert lib.connect_material_expressions(vec(m, f'{NAMES[k]}{i}', -2100 - 500 * at, 1400 + 210 * i), '', mask, f'{k}{i}')
  assert lib.connect_material_expressions(vec(m, 'KeepLean', -1500, 2300), '', mask, 'KL')
  says = lib.create_material_expression(m, u.MaterialExpressionScalarParameter, -1500, 2500)   # read by AWWResourceNode::Open: this bark can show a slanting cut, and so many of them
  says.set_editor_property('parameter_name', 'Slants'); says.set_editor_property('default_value', float(SLOTS))
  kept = custom(m, 'return M*(S>0?1:1);', u.CustomMaterialOutputType.CMOT_FLOAT1, ['M', 'S'], -500, 1400)   # joined to the mask, or the compiler would drop the number
  assert lib.connect_material_expressions(mask, '', kept, 'M') and lib.connect_material_expressions(says, '', kept, 'S')
  assert lib.connect_material_property(kept, '', u.MaterialProperty.MP_OPACITY_MASK)
  was, out = lib.get_material_property_input_node(m, u.MaterialProperty.MP_BASE_COLOR), lib.get_material_property_input_node_output_name(m, u.MaterialProperty.MP_BASE_COLOR)
  if was:
      inner = custom(m, 'return S<0?float3(.42,.28,.15):C;', u.CustomMaterialOutputType.CMOT_FLOAT3, ['C', 'S'], -300, 1100)
      assert lib.connect_material_expressions(was, out, inner, 'C')
      assert lib.connect_material_expressions(lib.create_material_expression(m, u.MaterialExpressionTwoSidedSign, -600, 1200), '', inner, 'S')
      assert lib.connect_material_property(inner, '', u.MaterialProperty.MP_BASE_COLOR)
  lib.recompile_material(m); eal.save_loaded_asset(m, False)
  return m

def solid(path):   # is it saved as one the engine takes for solid? The flag is only written when it is set
    return b'bCanMaskedBeAssumedOpaque' in open(u.Paths.convert_relative_path_to_full(u.Paths.project_content_dir()) + path.removeprefix('/Game/') + '.uasset', 'rb').read()

def handed(mi, path):   # a twin on M_Default_Notch that looks like mi, whatever that stands on
    folder, name = path.rsplit('/', 1)
    t = tools.create_asset(name, folder, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()); assert t, path
    lib.set_material_instance_parent(t, parent)
    has = lambda names: {str(n) for n in names}
    theirs = has(lib.get_static_switch_parameter_names(mi))
    for n in has(lib.get_static_switch_parameter_names(parent)):   # the two parents do not agree on what is on by itself: say all of them
        lib.set_material_instance_static_switch_parameter_value(t, n, n in theirs and lib.get_material_instance_static_switch_parameter_value(mi, n))
    lost = [n for n in ('bHasBaseColorTexture', 'bHasNormalTexture') if n in theirs and lib.get_material_instance_static_switch_parameter_value(t, n) != lib.get_material_instance_static_switch_parameter_value(mi, n)]
    assert not lost, f'{path}: {lost} did not take'   # what the setter returns says nothing (UE-291403)
    for n in has(lib.get_scalar_parameter_names(mi)) & has(lib.get_scalar_parameter_names(parent)): lib.set_material_instance_scalar_parameter_value(t, n, lib.get_material_instance_scalar_parameter_value(mi, n))
    for n in has(lib.get_vector_parameter_names(mi)) & has(lib.get_vector_parameter_names(parent)): lib.set_material_instance_vector_parameter_value(t, n, lib.get_material_instance_vector_parameter_value(mi, n))
    for n in has(lib.get_texture_parameter_names(mi)) & has(lib.get_texture_parameter_names(parent)):
        if pic := lib.get_material_instance_texture_parameter_value(mi, n): lib.set_material_instance_texture_parameter_value(t, n, pic)
    assert lib.get_material_instance_texture_parameter_value(t, 'BaseColorTexture') == lib.get_material_instance_texture_parameter_value(mi, 'BaseColorTexture'), f'{path} has not the bark of its tree'
    return t

BARK = '/Game/Genesis/Found/Base/M_FoundBark'
parent, twins = notched(SRC, DST), 0
parents = {SRC: parent, **({BARK: notched(BARK, f'{FX}/M_FoundBark_Notch')} if eal.does_asset_exist(BARK) else {})}
for m in parents.values(): assert not solid(at := m.get_path_name().split('.')[0]), f'{at} is saved as a solid material: no tree could be cut'
for d in [*reg.get_assets_by_path('/Game/Props', recursive=True), *(d for d in reg.get_assets_by_path('/Game/Genesis/Found', recursive=True) if any(k in str(d.package_name) for k in ('/GX_Pine', '/GX_Spruce', '/GX_SnowSpruceA', '/GX_Tree_')) and ('Young' not in str(d.package_name) or 'AcaciaYoung' in str(d.package_name)))]:
    name = str(d.asset_name)
    if str(d.asset_class_path.asset_name) != 'MaterialInstanceConstant' or name.endswith('_Cut') or not ('trunk' in name.lower() or 'bark' in name.lower()): continue
    mi = d.get_asset()
    base = mi.get_base_material() and mi.get_base_material().get_path_name().split('.')[0]
    if not base or (base != SRC and '/GX_' not in str(d.package_name)): continue
    path = str(d.package_name) + '_Cut'
    if base in parents:
        twin = eal.duplicate_asset(str(d.package_name), path)
        lib.set_material_instance_parent(twin, parents[base])
    else: twin = handed(mi, path)
    o = twin.get_editor_property('base_property_overrides')   # nothing of the original may undo the mask
    was = (o.get_editor_property('override_blend_mode'), o.get_editor_property('override_opacity_mask_clip_value'), o.get_editor_property('opacity_mask_clip_value'))
    for k in ('override_blend_mode', 'override_opacity_mask_clip_value', 'override_two_sided'): o.set_editor_property(k, False)
    twin.set_editor_property('base_property_overrides', o)
    u.log_warning(f'WW notch twin {name}: overrides were blend {was[0]} clip {was[1]} {was[2]}')
    lib.update_material_instance(twin)
    eal.save_loaded_asset(twin, False); twins += 1

old = f'{FX}/InterchangeAssets_gltf_Substrate_M_GLTF_Notch'   # what they stood on before
if eal.does_asset_exist(old): eal.delete_asset(old)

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

# The bared wood. UV: the place on the round, .5 .5 the heart, .5 away from it the bark.
cut = u.load_asset(f'{FX}/M_CutWood') or tools.create_asset('M_CutWood', FX, u.Material, u.MaterialFactoryNew())
lib.delete_all_material_expressions(cut)
cut.set_editor_property('two_sided', True)
uv, up = lib.create_material_expression(cut, u.MaterialExpressionTextureCoordinate, -1000, 0), local(cut, -1000, 300)
NOISE = '''struct FN{float h(float2 p){return frac(sin(dot(p,float2(127.1,311.7)))*43758.5453);}
float n(float2 p){float2 i=floor(p),f=frac(p);f=f*f*(3-2*f);return lerp(lerp(h(i),h(i+float2(1,0)),f.x),lerp(h(i+float2(0,1)),h(i+1),f.x),f.y);}} F;
float2 q=UV*2-1; float r=length(q),a=atan2(q.y,q.x);
float wob=(F.n(q*2.3+7)-.5)*.16+(F.n(q*6+3)-.5)*.035;
float ring=.5+.5*sin((r+wob*r)*78+F.n(q*3)*2);
float saw=F.n(float2(a*30,r*9)); float crack=smoothstep(.965,1.,F.n(float2(a*5.5,1.3)))*smoothstep(.95,.2,r);
'''
wcol = custom(cut, NOISE + '''float3 c=lerp(float3(.50,.31,.155),float3(.74,.56,.33),smoothstep(.15,.75,r));
c*=lerp(.76,1.06,ring)*(.88+.2*saw); c*=1-.6*crack;
c=lerp(c,float3(.83,.70,.47),smoothstep(.86,.90,r+wob*.25)*.6);              // the pale young wood under the bark
float bark=smoothstep(.955,.985,r+wob*.3+(F.n(q*14)-.5)*.03);
c=lerp(c,float3(.20,.125,.075)*(.75+.5*F.n(q*40)),bark); return c;''', u.CustomMaterialOutputType.CMOT_FLOAT3, ['UV', 'LP'], -500, 0)
wrgh = custom(cut, NOISE + 'return lerp(.62,.95,r)+.1*(ring-.5);', u.CustomMaterialOutputType.CMOT_FLOAT1, ['UV', 'LP'], -500, 300)
for n in (wcol, wrgh): assert lib.connect_material_expressions(uv, '', n, 'UV') and lib.connect_material_expressions(up, '', n, 'LP')
assert lib.connect_material_property(wcol, '', u.MaterialProperty.MP_BASE_COLOR) and lib.connect_material_property(wrgh, '', u.MaterialProperty.MP_ROUGHNESS)
lib.recompile_material(cut); eal.save_loaded_asset(cut, False)

gone = u.load_asset(f'{FX}/M_Gone') or tools.create_asset('M_Gone', FX, u.Material, u.MaterialFactoryNew())
lib.delete_all_material_expressions(gone)
gone.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED)
zero = lib.create_material_expression(gone, u.MaterialExpressionConstant, -300, 0); zero.set_editor_property('r', 0.)
assert lib.connect_material_property(zero, '', u.MaterialProperty.MP_OPACITY_MASK)
# The trees and the chips are Nanite: without the flag the packaged game draws both in the engine's grey default.
chip = u.load_asset(f'{FX}/M_Chip')
for x in (gone, chip):
    x.set_editor_property('used_with_nanite', True)
    x.set_editor_property('used_with_voxels', True)   # the needles far off are voxels: a felled fir would have kept a grey ghost of them
    lib.recompile_material(x); eal.save_loaded_asset(x, False)
u.log_warning(f'WW notch fx: {twins} trunk twins on {[m.get_name() for m in parents.values()]}')
