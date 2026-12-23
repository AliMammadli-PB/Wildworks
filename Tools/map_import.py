"""The paper map and the friends' notes as things in the hands: /Game/Genesis/UI/SM_PaperMap, a sheet of 60 x 45 cm that has been folded in nine, and M_PaperMap on it.
Before it: python3 Tools/island_map.py (the pictures) and Tools/ui_import.py. Run headless like the others. GenesisMap.cpp gives the material its
two living pictures: Walked, where the player has been, and Ink, what is written on the sheet."""
import math
import unreal as u
UI = '/Game/Genesis/UI'; eal, lib = u.EditorAssetLibrary, u.MaterialEditingLibrary
pic = lambda n: u.load_asset(f'{UI}/{n}') or (_ for _ in ()).throw(AssertionError(f'{n}: run Tools/ui_import.py first'))
for n in ('MapIsland', 'MapPaper', 'MapCoast'):
    t = pic(n); t.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_BC7); t.set_editor_property('address_x', u.TextureAddress.TA_CLAMP); t.set_editor_property('address_y', u.TextureAddress.TA_CLAMP); eal.save_loaded_asset(t, False)

path = f'{UI}/M_PaperMap'; m = u.load_asset(path) if eal.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset('M_PaperMap', UI, u.Material, u.MaterialFactoryNew())
lib.delete_all_material_expressions(m); m.set_editor_property('two_sided', True)
white = u.load_asset('/Engine/EngineResources/WhiteSquareTexture'); black = u.load_asset('/Engine/EngineResources/Black') or white
def picture(name, first, y): e = lib.create_material_expression(m, u.MaterialExpressionTextureObjectParameter, -900, y); e.set_editor_property('parameter_name', name); e.set_editor_property('texture', first); e.set_editor_property('sampler_type', u.MaterialSamplerType.SAMPLERTYPE_COLOR); return e
c = lib.create_material_expression(m, u.MaterialExpressionCustom, -400, 0)
c.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT3)
c.set_editor_property('code', '''float3 P=Texture2DSample(Paper,PaperSampler,UV).rgb;
if(Side<0) return P*.93; // its back is empty
float2 I=float2(UV.x/.75,UV.y); float In=step(I.x,1.);
float4 L=Texture2DSample(Land,LandSampler,I), K=Texture2DSample(Coast,CoastSampler,I);
// where the player has been: the brush leaves a ragged, speckled rim, not a clean line
float N=frac(sin(dot(floor(UV*float2(760,570)),float2(12.9898,78.233)))*43758.5453)-.5;
float M=smoothstep(.22,.62,Texture2DSample(Walked,WalkedSampler,I).r+N*.3);
float3 C=lerp(P,K.rgb*P*1.2,K.a*In*Chart);
C=lerp(C,L.rgb*lerp(1.,P*1.25,.5),L.a*In*M);
return C*Texture2DSample(Ink,InkSampler,UV).rgb;''')
names = ['UV', 'Side', 'Chart', 'Paper', 'Land', 'Coast', 'Walked', 'Ink']; c.set_editor_property('inputs', [])
rows = []
for n in names: i = u.CustomInput(); i.set_editor_property('input_name', n); rows.append(i)
c.set_editor_property('inputs', rows)
chart = lib.create_material_expression(m, u.MaterialExpressionScalarParameter, -900, 200); chart.set_editor_property('parameter_name', 'Chart'); chart.set_editor_property('default_value', 0.)   # 1 once the chart from the plane has been read
for e, n in ((lib.create_material_expression(m, u.MaterialExpressionTextureCoordinate, -900, 0), 'UV'), (lib.create_material_expression(m, u.MaterialExpressionTwoSidedSign, -900, 100), 'Side'), (chart, 'Chart'), (picture('Paper', pic('MapPaper'), 300), 'Paper'),
             (picture('Land', pic('MapIsland'), 500), 'Land'), (picture('Coast', pic('MapCoast'), 700), 'Coast'), (picture('Walked', black, 900), 'Walked'), (picture('Ink', white, 1100), 'Ink')):
    assert lib.connect_material_expressions(e, '', c, n), n
assert lib.connect_material_property(c, '', u.MaterialProperty.MP_BASE_COLOR)
for v, prop in ((.93, u.MaterialProperty.MP_ROUGHNESS), (.18, u.MaterialProperty.MP_SPECULAR)):
    k = lib.create_material_expression(m, u.MaterialExpressionConstant, -400, int(400 + 100 * v)); k.set_editor_property('r', v); assert lib.connect_material_property(k, '', prop)
lib.recompile_material(m); eal.save_loaded_asset(m, False)

# ---- the sheet: page up is +X, page right +Y, its face +Z
A, B = 48, 36; points, uv, corners = [], [], []
fold = lambda t: abs(((t * 3 + .5) % 1) - .5) * 2   # 0 on the creases at the thirds and at the edges, 1 between them
for j in range(B + 1):
    for i in range(A + 1):
        s, t = i / A, j / B; x, y = 22.5 - 45 * t, -30 + 60 * s
        z = .55 * (fold(s) ** .8) * (1 if int(s * 3) % 2 else -1) + .4 * (fold(t) ** .8) * (1 if int(t * 3) % 2 else -1) + 1.5 * (2 * s - 1) ** 4 + .9 * max(0, 1 - t * 4) ** 2 + .12 * math.sin(s * 23 + t * 9) * math.sin(t * 17)
        points.append(u.Vector(x, y, z)); uv.append(u.Vector2D(s, t))
for j in range(B):
    for i in range(A): q = j * (A + 1) + i; corners += [q, q + 1, q + A + 1, q + 1, q + A + 2, q + A + 1]
s = u.WWStream.make_sheet(f'{UI}/SM_PaperMap', points, uv, [u.LinearColor(1, 1, 1, 1)] * len(points), corners, m, False); assert s
eal.save_loaded_asset(s, False); b = s.get_bounds()

# ---- a page of the friends' notes (Tools/notes_art.py), 21 x 15 cm: M_NoteSheet, whose Page GenesisNotes.cpp sets, on SM_NoteSheet
path = f'{UI}/M_NoteSheet'; n = u.load_asset(path) if eal.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset('M_NoteSheet', UI, u.Material, u.MaterialFactoryNew())
lib.delete_all_material_expressions(n); n.set_editor_property('two_sided', True); n.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED)
page = lib.create_material_expression(n, u.MaterialExpressionTextureSampleParameter2D, -700, 0); page.set_editor_property('parameter_name', 'Page'); page.set_editor_property('texture', pic('Note_mastEN'))
back = lib.create_material_expression(n, u.MaterialExpressionConstant3Vector, -700, 300); back.set_editor_property('constant', u.LinearColor(.74, .70, .60))
face = lib.create_material_expression(n, u.MaterialExpressionTwoSidedSign, -700, 420); pick = lib.create_material_expression(n, u.MaterialExpressionCustom, -300, 0)
pick.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT3); pick.set_editor_property('code', 'return Side>0?Front.rgb:Back.rgb;')
rows = []
for name in ('Side', 'Front', 'Back'): i = u.CustomInput(); i.set_editor_property('input_name', name); rows.append(i)
pick.set_editor_property('inputs', rows)
for e, out, pin in ((face, '', 'Side'), (page, 'RGB', 'Front'), (back, '', 'Back')): assert lib.connect_material_expressions(e, out, pick, pin), pin
assert lib.connect_material_property(pick, '', u.MaterialProperty.MP_BASE_COLOR) and lib.connect_material_property(page, 'A', u.MaterialProperty.MP_OPACITY_MASK)
for v, prop in ((.88, u.MaterialProperty.MP_ROUGHNESS), (.2, u.MaterialProperty.MP_SPECULAR)):
    k = lib.create_material_expression(n, u.MaterialExpressionConstant, -300, int(400 + 100 * v)); k.set_editor_property('r', v); assert lib.connect_material_property(k, '', prop)
lib.recompile_material(n); eal.save_loaded_asset(n, False)
A, B = 28, 20; points, uv, corners = [], [], []
for j in range(B + 1):
    for i in range(A + 1):
        s1, t = i / A, j / B; x, y = 7.5 - 15 * t, -10.5 + 21 * s1
        z = .35 * abs(2 * s1 - 1) ** 1.3 + .22 * abs(2 * t - 1) - .5 * max(0, t - .72) ** 2 * 4 + .5 * (2 * s1 - 1) ** 6 + .07 * math.sin(s1 * 19 + t * 7) * math.sin(t * 13)   # opened out again, still bent where it was folded
        points.append(u.Vector(x, y, z)); uv.append(u.Vector2D(s1, t))
for j in range(B):
    for i in range(A): q = j * (A + 1) + i; corners += [q, q + 1, q + A + 1, q + 1, q + A + 2, q + A + 1]
leaf = u.WWStream.make_sheet(f'{UI}/SM_NoteSheet', points, uv, [u.LinearColor(1, 1, 1, 1)] * len(points), corners, n, False); assert leaf; eal.save_loaded_asset(leaf, False)
u.log_warning(f'WW paper map: {2 * b.box_extent.y:.0f} x {2 * b.box_extent.x:.0f} cm, {s.get_num_triangles(0)} triangles')
