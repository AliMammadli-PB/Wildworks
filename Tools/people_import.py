"""The friend's body for two in one world: Art/genesis/people/GX_Mate.glb (Art/blender/people.py; Microsoft Rocketbox, MIT) to /Game/Genesis/People/GX_Mate,
on the mannequin's bones, with a skin of our own whose Tint gives the jacket its colour (UGenesisSession::MateTick). Needs a real renderer (no -nullrhi).
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/people_import.py -unattended -RenderOffscreen -nosound"""
import unreal as u
from pathlib import Path
SRC, DEST, NAME = Path(__file__).resolve().parents[1] / 'Art/genesis/people', '/Game/Genesis/People', 'GX_Mate'
lib, eal, tools = u.MaterialEditingLibrary, u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
reg = u.AssetRegistryHelpers.get_asset_registry()
raw = f'{DEST}/Raw'
if eal.does_asset_exist(f'{DEST}/{NAME}'): eal.delete_asset(f'{DEST}/{NAME}')
t = u.AssetImportTask(); t.filename, t.destination_path = str(SRC / f'{NAME}.glb'), raw
t.automated = t.replace_existing = t.save = True
tools.import_asset_tasks([t])
got = {str(d.package_name): d.get_asset() for d in reg.get_assets_by_path(raw, recursive=True)}
mesh = next((a for a in got.values() if isinstance(a, u.SkeletalMesh)), None); assert mesh, f'no body among {sorted(got)}'
pics = {a.get_name(): a for a in got.values() if isinstance(a, u.Texture2D)}

def pic(part, kind):
    p = next((a for n, a in pics.items() if f'_{part}_{kind}' in n), None); assert p, f'{part}_{kind} not among {sorted(pics)}'
    p.set_editor_property('srgb', kind == 'C')
    p.set_editor_property('compression_settings', {'C': u.TextureCompressionSettings.TC_DEFAULT, 'N': u.TextureCompressionSettings.TC_NORMALMAP, 'R': u.TextureCompressionSettings.TC_MASKS}[kind])
    if kind == 'N': p.set_editor_property('flip_green_channel', True)   # glTF has them for OpenGL
    p.set_editor_property('virtual_texture_streaming', False); eal.save_loaded_asset(p, False); return p

at = f'{DEST}/M_Person'
if eal.does_asset_exist(at): lib.delete_all_material_expressions(m := u.load_asset(at))
else: m = tools.create_asset('M_Person', DEST, u.Material, u.MaterialFactoryNew())
m.set_editor_property('used_with_skeletal_mesh', True); m.set_editor_property('two_sided', True)
S, P = u.MaterialSamplerType, u.MaterialProperty
def read(name, texture, kind, y):
    e = lib.create_material_expression(m, u.MaterialExpressionTextureSampleParameter2D, -700, y)
    for k, v in dict(parameter_name=name, texture=texture, sampler_type=kind).items(): e.set_editor_property(k, v)
    return e
colour, normal, rough = read('Colour', pic('body', 'C'), S.SAMPLERTYPE_COLOR, 0), read('Normals', pic('body', 'N'), S.SAMPLERTYPE_NORMAL, 300), read('Shine', pic('body', 'R'), S.SAMPLERTYPE_MASKS, 600)
tint = lib.create_material_expression(m, u.MaterialExpressionVectorParameter, -700, -250); tint.set_editor_property('parameter_name', 'Tint'); tint.set_editor_property('default_value', u.LinearColor(1, 1, 1, 1))
dyed = lib.create_material_expression(m, u.MaterialExpressionMultiply, -350, 0)
dull = lib.create_material_expression(m, u.MaterialExpressionConstant, -350, 200); dull.set_editor_property('r', .35)
assert lib.connect_material_expressions(colour, 'RGB', dyed, 'A') and lib.connect_material_expressions(tint, '', dyed, 'B')
for e, out, p in ((dyed, '', P.MP_BASE_COLOR), (normal, 'RGB', P.MP_NORMAL), (rough, 'G', P.MP_ROUGHNESS), (dull, '', P.MP_SPECULAR)): assert lib.connect_material_property(e, out, p), p
lib.recompile_material(m); eal.save_loaded_asset(m, False)

slots = list(mesh.get_editor_property('materials')); worn = []
for s in slots:
    name = str(s.get_editor_property('material_slot_name')); old = s.get_editor_property('material_interface'); word = f'{name} {old.get_name() if old else ""}'
    part = 'head' if 'head' in word else 'body'; what = 'Jacket' if 'Jacket' in word else part
    x = u.load_asset(f'{DEST}/MI_Mate_{what}') if eal.does_asset_exist(f'{DEST}/MI_Mate_{what}') else tools.create_asset(f'MI_Mate_{what}', DEST, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    lib.set_material_instance_parent(x, m)
    for n, k in (('Colour', 'C'), ('Normals', 'N'), ('Shine', 'R')): lib.set_material_instance_texture_parameter_value(x, n, pic(part, k))
    lib.update_material_instance(x); eal.save_loaded_asset(x, False); s.set_editor_property('material_interface', x); worn.append(what)
mesh.set_editor_property('materials', slots)
assert 'Jacket' in worn, worn
eal.save_loaded_asset(mesh, False); assert eal.rename_asset(mesh.get_path_name(), f'{DEST}/{NAME}')
mesh = u.load_asset(f'{DEST}/{NAME}'); b = mesh.get_bounds()
u.log_warning(f'WW people: {NAME}, slots {worn}, {b.box_extent.z * 2:.0f} cm tall, looks along {"Y" if b.box_extent.x > b.box_extent.y else "X"} (arms out along the other)')
