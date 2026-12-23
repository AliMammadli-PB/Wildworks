"""The player's character: /Game/Genesis/Character/Survivor from the files the project owner supplied (Fab / CGTrader,
"Survival Character FREE" by Arberry; no AI use, and not to be redistributed as files: both folders stay out of git, only the
packaged game carries it; docs/ASSET_LICENSES.md).
Expects Art/user/survival_character/survival_character.fbx and, beside it, maps/<name>.png|jpg made by --maps:
  python3 Tools/character_import.py --maps <folder with Textures/Textures>     (needs Pillow; sizes the maps for the game)
  UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<full path>/Tools/character_import.py -unattended -AllowCommandletRendering
With -wwslots it only puts the materials back on the mesh that is there already."""
import sys
from pathlib import Path
SRC, DEST = Path(__file__).resolve().parents[1] / 'Art/user/survival_character', '/Game/Genesis/Character'
ORM = 'OcclusionRoughnessMetallic'
# our name: file in Textures/Textures, longest side kept
MAPS = {}
for part, size in (('Backpack', 2048), ('Jacket', 4096), ('Gloves', 4096), ('Jeans', 2048), ('Shoes', 2048)):
    for ours, theirs in (('C', 'BaseColor'), ('N', 'Normal'), ('M', ORM)): MAPS[f'{part}_{ours}'] = (f'{part}/{part}_{theirs}.jpg', size)
for tile in (1001, 1002, 1003):
    for ours, theirs in (('C', 'BaseColor'), ('N', 'Normal'), ('M', ORM)): MAPS[f'Body{tile}_{ours}'] = (f'Body/Body_{theirs}.{tile}.png', 2048)
MAPS.update(Hair_C=('HairStyle/HairBrown_Diffuse_2.jpg', 2048), Hair_A=('HairStyle/HairBrown_Alpha.jpg', 2048), Hair_N=('HairStyle/HairBrown_Normal.jpg', 2048),
            Brow_C=('Eyebrow_EyeLeashes/Eyebrows_BaseColor.jpg', 1024), Brow_A=('Eyebrow_EyeLeashes/Eyebrows_Opacity.jpg', 1024),
            Eye_C=('Eye/Eye_BaseColor.png', 1024), Mouth_C=('Mouth/TeethBaseColor.png', 1024), Mouth_N=('Mouth/Teet_Normal.png', 1024), Mouth_M=('Mouth/Teeth_ORM.png', 1024))

if '--maps' in sys.argv:
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    root = Path(sys.argv[sys.argv.index('--maps') + 1])
    (SRC / 'maps').mkdir(parents=True, exist_ok=True)
    for name, (file, size) in MAPS.items():
        found = next((p for p in root.rglob(Path(file).name)), None)
        assert found, file
        im = Image.open(found).convert('L' if name.endswith('_A') else 'RGB')
        im.thumbnail((size, size), Image.LANCZOS)
        im.save(SRC / 'maps' / f'{name}.png')
        print(name, im.size)
    sys.exit()

import unreal as u
lib, eal, tools = u.MaterialEditingLibrary, u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
def bring(file, dest, name):
    t = u.AssetImportTask()
    t.filename, t.destination_path, t.destination_name = str(file), dest, name
    t.automated = t.replace_existing = t.save = True
    return t
if '-wwslots' not in u.SystemLibrary.get_command_line(): tools.import_asset_tasks([bring(SRC / 'maps' / f'{n}.png', f'{DEST}/Maps', n) for n in MAPS])
T = u.MaterialSamplerType
for n in MAPS:
    x = u.load_asset(f'{DEST}/Maps/{n}'); assert x, n
    kind = n[-1]
    if kind != 'C':
        x.set_editor_property('srgb', False)
        x.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_NORMALMAP if kind == 'N' else u.TextureCompressionSettings.TC_MASKS)
    x.set_editor_property('virtual_texture_streaming', False)
    eal.save_loaded_asset(x, False)

def material(name, alpha=False):
    m = u.load_asset(f'{DEST}/{name}') or tools.create_asset(name, DEST, u.Material, u.MaterialFactoryNew())
    lib.delete_all_material_expressions(m)
    m.set_editor_property('used_with_skeletal_mesh', True)
    if alpha:
        m.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED); m.set_editor_property('two_sided', True)
        m.set_editor_property('opacity_mask_clip_value', .33); m.set_editor_property('dither_opacity_mask', True)
    return m
def tex(m, map_, y):
    s = lib.create_material_expression(m, u.MaterialExpressionTextureSample, -500, y)
    s.set_editor_property('texture', u.load_asset(f'{DEST}/Maps/{map_}'))
    s.set_editor_property('sampler_type', {'C': T.SAMPLERTYPE_COLOR, 'N': T.SAMPLERTYPE_NORMAL}.get(map_[-1], T.SAMPLERTYPE_MASKS))
    return s
def plug(node, out, prop): assert lib.connect_material_property(node, out, prop), (node, out, prop)
P = u.MaterialProperty
made = {}
def pbr(part):
    m = material(f'M_{part}')
    c, n, a = tex(m, f'{part}_C', 0), tex(m, f'{part}_N', 300), tex(m, f'{part}_M', 600)
    plug(n, 'RGB', P.MP_NORMAL); plug(a, 'R', P.MP_AMBIENT_OCCLUSION); plug(a, 'B', P.MP_METALLIC)
    # Out of the water cloth and skin are darker and shine until they are dry (Wet, 0 to 1, told by GenesisCold.cpp).
    wet = lib.create_material_expression(m, u.MaterialExpressionScalarParameter, -500, 900); wet.set_editor_property('parameter_name', 'Wet'); wet.set_editor_property('default_value', 0.)
    for node, out, to, prop, y in ((c, 'RGB', .58, P.MP_BASE_COLOR, 0), (a, 'G', .38, P.MP_ROUGHNESS, 700)):
        less = lib.create_material_expression(m, u.MaterialExpressionLinearInterpolate, -300, y + 60); less.set_editor_property('const_a', 1.); less.set_editor_property('const_b', to)
        by = lib.create_material_expression(m, u.MaterialExpressionMultiply, -140, y)
        assert lib.connect_material_expressions(wet, '', less, 'Alpha') and lib.connect_material_expressions(node, out, by, 'A') and lib.connect_material_expressions(less, '', by, 'B')
        plug(by, '', prop)
    lib.recompile_material(m); eal.save_loaded_asset(m, False); made[part] = m
for part in ('Backpack', 'Jacket', 'Gloves', 'Jeans', 'Shoes', 'Mouth', 'Body1001', 'Body1002', 'Body1003'): pbr(part)
def flat(name, color, alpha=None, rough=.55, normal=None):
    m = material(f'M_{name}', bool(alpha))
    plug(tex(m, color, 0), 'RGB', P.MP_BASE_COLOR)
    if alpha: plug(tex(m, alpha, 300), 'R', P.MP_OPACITY_MASK)
    if normal: plug(tex(m, normal, 600), 'RGB', P.MP_NORMAL)
    r = lib.create_material_expression(m, u.MaterialExpressionConstant, -300, 900); r.set_editor_property('r', rough)
    plug(r, '', P.MP_ROUGHNESS)
    lib.recompile_material(m); eal.save_loaded_asset(m, False); made[name] = m
flat('Hair', 'Hair_C', 'Hair_A', .5, 'Hair_N'); flat('Brow', 'Brow_C', 'Brow_A', .7); flat('Eye', 'Eye_C', None, .12)

slots_only = '-wwslots' in u.SystemLibrary.get_command_line()
for a in () if slots_only else ('Survivor', 'Survivor_Skeleton', 'Survivor_PhysicsAsset'):
    if eal.does_asset_exist(f'{DEST}/{a}'): eal.delete_asset(f'{DEST}/{a}')
before = set(eal.list_assets(DEST))
if not slots_only: tools.import_asset_tasks([bring(SRC / 'survival_character.fbx', DEST, 'Survivor')])
new = [p.split('.')[0] for p in eal.list_assets(DEST) if p not in before]
meshes = [x for x in (u.load_asset(p) for p in ([f'{DEST}/Survivor'] if slots_only else new)) if isinstance(x, u.SkeletalMesh)]
u.log_warning(f'WWC imported {[(m.get_name(), len(m.materials)) for m in meshes]} of {len(new)} new assets')
assert len(meshes) == 1, 'the parts must come in as one skeletal mesh'
mesh = meshes[0]
if mesh.get_name() != 'Survivor' or mesh.get_path_name().rsplit('/', 1)[0] != DEST: assert eal.rename_asset(mesh.get_path_name().split('.')[0], f'{DEST}/Survivor')
# Head, trunk and arms of the body each use their own picture tile (1001 to 1003).
SLOTS = {'Head': 'Body1001', 'Body2': 'Body1002', 'Arms': 'Body1003', 'Backpack2': 'Backpack', 'Jacket1': 'Jacket', 'Gloves1': 'Gloves', 'Jeans1': 'Jeans', 'Shoes1': 'Shoes',
         'Mouth': 'Mouth', 'Hair3': 'Hair', 'Brows_Leashes': 'Brow', 'Eye': 'Eye'}
# A new list: what the loop hands out are copies, and writing to them left the mesh in the file's own blank white (0.4.1 to 0.5.0).
slots = []
for s in mesh.materials:
    name = str(s.material_slot_name)
    key = next((k for k in sorted(SLOTS, key=len, reverse=True) if k.lower() in name.lower()), None)
    u.log_warning(f'WWC slot {name} -> {key and SLOTS[key]}')
    assert key, f'no material for the slot {name}'
    slots.append(u.SkeletalMaterial(material_interface=made[SLOTS[key]], material_slot_name=s.material_slot_name, uv_channel_data=s.uv_channel_data))
mesh.set_editor_property('materials', slots)
eal.save_loaded_asset(mesh, False)
worn = [s.material_interface.get_path_name() for s in u.load_asset(f'{DEST}/Survivor').materials]
assert all(w.startswith(f'{DEST}/M_') for w in worn), worn
b = mesh.get_bounds()
u.log_warning(f'WWC Survivor extent {b.box_extent} origin {b.origin}, {len(slots)} slots')
