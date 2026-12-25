"""The wood's commonest tree drawn as voxels from afar, like every other needle tree of the island. SM_Fir_A to C and the saplings are Poly Haven's: needles
painted on cards and cut out by a mask. import_assets.py keeps their area (PRESERVE_AREA), so they are cards with holes at every distance; Epic on that:
"introduces a lot of overdraw" (https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-foliage). GX_Pine*, GX_Spruce* and GX_Tree_* are VOXELIZE since 0.9.0.
Only the shape far off changes: no model, picture, place, collision or felling. What it gives is NOT measured; compare a near, a middle and a far wood before it is kept.
Run after import_assets.py, fir_bark.py and leaf_skins.py:
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/fir_voxels.py -unattended -RenderOffscreen -nosound
  -wwundo   back to PRESERVE_AREA (the materials' flag stays, it does no harm)
Writes: the six meshes, and those of their base materials that lacked the flag. Look for "WWV"; "WWV BAD" is a fault, and then no mesh has been changed:
without used_with_voxels on the material the packaged game would draw the far trees in the engine's grey."""
import unreal as u
eal, lib, sms = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
WHICH = [('fir_tree_01', f'SM_Fir_{k}') for k in 'ABC'] + [('fir_sapling', f'SM_FirSapling_{k}') for k in 'ABC']
undo = '-wwundo' in u.SystemLibrary.get_command_line().lower()
want = u.NaniteShapePreservation.PRESERVE_AREA if undo else u.NaniteShapePreservation.VOXELIZE
bad = []
def fault(s): bad.append(s); u.log_error(f'WWV BAD {s}')

meshes, bases = [], {}
for folder, name in WHICH:
    m = u.load_asset(f'/Game/Props/{folder}/StaticMeshes/{name}')
    if not m: fault(f'{name} is missing'); continue
    if not sms.get_nanite_settings(m).enabled: fault(f'{name} is not Nanite'); continue
    meshes.append(m)
    for slot in m.static_materials:
        b = slot.material_interface.get_base_material() if slot.material_interface else None
        if not b or not b.get_path_name().startswith('/Game/'): fault(f'{name}: {slot.material_slot_name} stands on {b.get_path_name() if b else "nothing"}, which is not ours to change')
        else: bases[b.get_path_name()] = b

ready = []
if not undo and not bad:   # all of them have to take the flag before one is saved
    for path, b in bases.items():
        if b.get_editor_property('used_with_voxels'): u.log_warning(f'WWV {b.get_name()} has the flag already'); continue
        b.set_editor_property('used_with_voxels', True)
        for e in lib.recompile_material(b) or (): fault(f'{b.get_name()}: {str(e)[:400]}')
        ready.append(b)
if not bad:
    for b in ready:
        if not eal.save_loaded_asset(b, False): fault(f'{b.get_name()} was not saved')
        else: u.log_warning(f'WWV {b.get_name()} may be drawn as voxels now')
if not bad:
    for m in meshes:
        s = sms.get_nanite_settings(m); was = s.shape_preservation
        if was == want: u.log_warning(f'WWV {m.get_name()} is {want} already'); continue
        s.shape_preservation = want; sms.set_nanite_settings(m, s, apply_changes=True)
        if sms.get_nanite_settings(m).shape_preservation != want or not eal.save_loaded_asset(m, False): fault(f'{m.get_name()} did not take it')
        else: u.log_warning(f'WWV {m.get_name()}: {was} to {want}, {m.get_num_triangles(0)} triangles behind it')
u.log_warning(f'WWV done, {len(meshes)} models, {len(bad)} faults')
