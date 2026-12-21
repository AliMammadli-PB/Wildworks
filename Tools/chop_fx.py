"""Brings Art/genesis/chop (Tools/chop_art.py) into /Game/Props/FX: the three cut decals M_Cut_0..2 and the splinters
Chip_0..5 with their material M_Chip (a Color parameter: pale for wood, dark for bark)."""
import unreal as u
from pathlib import Path
DEST = '/Game/Props/FX'
SRC = Path(__file__).resolve().parents[1] / 'Art/genesis/chop'
lib, tools, eal = u.MaterialEditingLibrary, u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary
tasks = []
for f in sorted(SRC.glob('*.png')) + sorted(SRC.glob('*.obj')):
    t = u.AssetImportTask()
    t.filename = str(f); t.destination_path = DEST
    t.automated = t.replace_existing = t.save = True
    tasks.append(t)
tools.import_asset_tasks(tasks)
make = lambda name: u.load_asset(f'{DEST}/{name}') or tools.create_asset(name, DEST, u.Material, u.MaterialFactoryNew())
for i in range(3):
    m = make(f'M_Cut_{i}')
    lib.delete_all_material_expressions(m)
    m.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT)  # before the domain: a decal cannot be opaque even for a moment
    m.set_editor_property('material_domain', u.MaterialDomain.MD_DEFERRED_DECAL)
    tex = lib.create_material_expression(m, u.MaterialExpressionTextureSample, -500, 0)
    tex.set_editor_property('texture', u.load_asset(f'{DEST}/Cut_{i}'))
    rough = lib.create_material_expression(m, u.MaterialExpressionConstant, -500, 300)
    rough.set_editor_property('r', .9)
    assert lib.connect_material_property(tex, 'RGB', u.MaterialProperty.MP_BASE_COLOR) and lib.connect_material_property(tex, 'A', u.MaterialProperty.MP_OPACITY)
    assert lib.connect_material_property(rough, '', u.MaterialProperty.MP_ROUGHNESS)
    lib.recompile_material(m); eal.save_loaded_asset(m, False)
chip = make('M_Chip')
lib.delete_all_material_expressions(chip)
col = lib.create_material_expression(chip, u.MaterialExpressionVectorParameter, -500, 0)
col.set_editor_property('parameter_name', 'Color'); col.set_editor_property('default_value', u.LinearColor(.62, .45, .26, 1))
rough = lib.create_material_expression(chip, u.MaterialExpressionConstant, -500, 300)
rough.set_editor_property('r', .85)
assert lib.connect_material_property(col, '', u.MaterialProperty.MP_BASE_COLOR) and lib.connect_material_property(rough, '', u.MaterialProperty.MP_ROUGHNESS)
chip.set_editor_property('two_sided', True)
lib.recompile_material(chip); eal.save_loaded_asset(chip, False)
sms = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
found = 0
for i in range(6):
    mesh = u.load_asset(f'{DEST}/Chip_{i}')
    if not isinstance(mesh, u.StaticMesh):
        u.log_warning(f'WW chip {i}: not a static mesh ({mesh})'); continue
    if not sms.get_simple_collision_count(mesh): sms.add_simple_collisions(mesh, u.ScriptCollisionShapeType.BOX)   # or it cannot be thrown
    mesh.set_material(0, chip)
    b = mesh.get_bounding_box(); u.log_warning(f'WW chip {i}: {b.max.x - b.min.x:.1f} x {b.max.y - b.min.y:.1f} x {b.max.z - b.min.z:.1f} cm')
    eal.save_loaded_asset(mesh, False); found += 1
u.log_warning(f'WW chop fx: {found} splinters, 3 cuts')
