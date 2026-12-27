"""Brings the pieces a mined rock comes apart in (Art/blender/rubble.py, Art/genesis/rubble) into the game: /Game/Genesis/Rubble/GX_Rubble<Item>_00.. in the
skin of the rock they are cut from, and M_Break<Item> for the fresh break inside. Run it after found_import, whose materials they wear,
and before lighter: Nanite makes the box of the flat salt bed 6 cm wider, and then its pieces no longer seem to make it up.
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/rubble_import.py -unattended -RenderOffscreen -nosound
With -wwbreakonly only the materials M_Break<Item> are made anew; the pieces stay as they are."""
import json, re, sys
import unreal as u
from pathlib import Path
SRC, DEST = Path(__file__).resolve().parents[1] / 'Art/genesis/rubble', '/Game/Genesis/Rubble'
tools, eal, lib = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialEditingLibrary
sms, reg = u.get_editor_subsystem(u.StaticMeshEditorSubsystem), u.AssetRegistryHelpers.get_asset_registry()
told = json.loads((SRC / 'rubble.json').read_text(encoding='utf-8'))

def bring(f, where):
    assert f.stat().st_size > 1000, f'{f.name} is only a pointer: git lfs pull'
    t = u.AssetImportTask(); t.filename, t.destination_path = str(f), where
    t.automated = t.replace_existing = t.save = True
    tools.import_asset_tasks([t])

def fresh(kind):   # the break: three pictures, nothing more
    for part in ('Color', 'Normal', 'ORM'):
        bring(SRC / f'T_Break{kind}_{part}.jpg', DEST); x = u.load_asset(f'{DEST}/T_Break{kind}_{part}'); assert x, f'T_Break{kind}_{part} did not come in'
        x.set_editor_property('srgb', part == 'Color')
        if part == 'Normal': x.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_NORMALMAP); x.set_editor_property('flip_green_channel', True)   # drawn for OpenGL
        elif part == 'ORM': x.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_MASKS)
        eal.save_loaded_asset(x, False)
    at = f'{DEST}/M_Break{kind}'
    if eal.does_asset_exist(at): lib.delete_all_material_expressions(m := u.load_asset(at))
    else: m = tools.create_asset(f'M_Break{kind}', DEST, u.Material, u.MaterialFactoryNew())
    P, S = u.MaterialProperty, u.MaterialSamplerType
    for k, (part, sort) in enumerate((('Color', S.SAMPLERTYPE_COLOR), ('Normal', S.SAMPLERTYPE_NORMAL), ('ORM', S.SAMPLERTYPE_MASKS))):
        e = lib.create_material_expression(m, u.MaterialExpressionTextureSample, -500, 280 * k); e.set_editor_property('texture', u.load_asset(f'{DEST}/T_Break{kind}_{part}')); e.set_editor_property('sampler_type', sort)
        for out, into in dict(Color=(('RGB', P.MP_BASE_COLOR),), Normal=(('RGB', P.MP_NORMAL),), ORM=(('R', P.MP_AMBIENT_OCCLUSION), ('G', P.MP_ROUGHNESS), ('B', P.MP_METALLIC)))[part]:
            assert lib.connect_material_property(e, out, into), f'{kind} {part} {out}'
    m.set_editor_property('used_with_nanite', True)   # the pieces are Nanite: without it the packaged game drew their inside in the engine's grey
    lib.recompile_material(m); eal.save_loaded_asset(m, False); return m

def meshes(path): return [d.get_asset() for d in reg.get_assets_by_path(path, recursive=True) if str(d.asset_class_path.asset_name) == 'StaticMesh']

if '-wwbreakonly' in u.SystemLibrary.get_command_line():
    for kind in told: assert fresh(kind).get_editor_property('used_with_nanite'), kind
    u.log_warning(f'WW rubble: {len(told)} materials of the break made anew'); told = {}

for kind, plan in told.items():
    rock = u.load_asset(f'/Game/Genesis/Found/GX_Outcrop{kind}/StaticMeshes/GX_Outcrop{kind}'); assert rock, f'run found_import first: no GX_Outcrop{kind}'
    skins, inside, raw = [s.material_interface for s in rock.static_materials], fresh(kind), f'{DEST}/In{kind}'
    if eal.does_directory_exist(raw): eal.delete_directory(raw)
    bring(SRC / f'GX_Rubble{kind}.glb', raw); came = {str(m.get_name()): m for m in meshes(raw)}
    want = [f'GX_Rubble{kind}_{k:02d}' for k in range(plan['n'])]; missing = [w for w in want if w not in came]
    assert not missing, f'{kind}: {missing} did not come in, only {sorted(came)}'
    whole = None
    for name in want:
        at = f'{DEST}/{name}'
        if eal.does_asset_exist(at): eal.delete_asset(at)
        assert eal.rename_asset(str(came[name].get_path_name()).split('.')[0], at), name
        m = u.load_asset(at); worn = []
        for k, slot in enumerate(m.static_materials):   # by name: a piece without a crystal on it has one slot fewer
            word = f'{slot.material_slot_name} {slot.material_interface.get_name() if slot.material_interface else ""}'; which = re.search(r'Skin(\d)', word)
            assert which or 'Break' in word, f'{name}: what is slot {k}, "{word}"?'
            m.set_material(k, skins[min(int(which[1]), len(skins) - 1)] if which else inside); worn.append(which[0] if which else 'Break')
        sms.remove_collisions(m); sms.set_convex_decomposition_collisions(m, 1, 24, 20000)   # one hull: it has to fall
        if not sms.get_convex_collision_count(m): sms.add_simple_collisions(m, u.ScriptCollisionShapeType.NDOP26)
        assert sms.get_convex_collision_count(m) + sms.get_simple_collision_count(m), f'{name} has no body: it would fall through the ground'
        eal.save_loaded_asset(m, False); b = m.get_bounding_box(); whole = whole or [b.min, b.max]
        whole = [u.Vector(min(whole[0].x, b.min.x), min(whole[0].y, b.min.y), min(whole[0].z, b.min.z)), u.Vector(max(whole[1].x, b.max.x), max(whole[1].y, b.max.y), max(whole[1].z, b.max.z))]
    came.clear(); eal.delete_directory(raw)   # the plain materials that came with the file
    r = rock.get_bounding_box(); off = max(abs(whole[1].z - r.max.z), abs(whole[1].x - r.max.x), abs(whole[1].y - r.max.y), abs(whole[0].x - r.min.x), abs(whole[0].y - r.min.y))
    u.log_warning(f'WW rubble {kind}: {plan["n"]} pieces, together off the whole rock by {off:.1f} cm, the last one wears {worn}')
    assert off < 6, f'{kind}: the pieces do not make up the rock, they were cut from another one. Run Art/blender/rubble.py again'
u.log_warning('WW rubble import done')
