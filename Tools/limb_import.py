"""Brings in the boughs that break off a crown as the tree comes down (Art/blender/limbs.py, Art/genesis/limbs): /Game/Genesis/Found/Limbs/GX_Limb_<Tree>_0 and _1,
in the very materials of the tree they were cut from; the game finds what a tree wears by them (AWWResourceNode::Snap). Run it after found_import and leaf_skins.
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/limb_import.py -unattended -RenderOffscreen -nosound
Look for "WW limb" in the log; "WW limb BAD" is a fault."""
import sys
import unreal as u
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from since import due
SRC, DEST = Path(__file__).resolve().parents[1] / 'Art/genesis/limbs', '/Game/Genesis/Found/Limbs'
tools, eal, reg = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.AssetRegistryHelpers.get_asset_registry()
sms = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
bad = n = 0

def fault(s):
    global bad
    bad += 1; u.log_error(f'WW limb BAD {s}')

for f in sorted(SRC.glob('GX_Limb_*.glb')):
    if not due(f): continue
    assert f.stat().st_size > 1000, f'{f.name} is only a pointer: git lfs pull'
    name, raw = f.stem.removeprefix('GX_Limb_'), f'{DEST}/In_{f.stem}'
    at = f'/Game/Props/fir_tree_01/StaticMeshes/{name}' if name.startswith('SM_Fir') else f'/Game/Genesis/Found/{name}/StaticMeshes/{name}'
    tree = u.load_asset(at) if eal.does_asset_exist(at) else None
    if not tree: fault(f'{name}: there is no {at}'); continue
    worn = {str(s.material_slot_name): s.material_interface for s in tree.static_materials}
    if eal.does_directory_exist(raw): eal.delete_directory(raw)
    t = u.AssetImportTask(); t.filename, t.destination_path = str(f), raw
    t.automated = t.replace_existing = t.save = True
    tools.import_asset_tasks([t])
    came = [d.get_asset() for d in reg.get_assets_by_path(raw, recursive=True) if str(d.asset_class_path.asset_name) == 'StaticMesh']
    if not came: fault(f'{name}: nothing came in')
    for path in [str(m.get_path_name()).split('.')[0] for m in came]:
        to = f'{DEST}/{path.rsplit("/", 1)[1]}'
        if eal.does_asset_exist(to): eal.delete_asset(to)
        if not eal.rename_asset(path, to): fault(f'{path} could not be moved to {to}'); continue
        m = u.load_asset(to); lost = []
        for k, slot in enumerate(m.static_materials):   # by name: both were made from the same model
            own = str(slot.material_slot_name); its = worn.get(own) or next((v for w, v in worn.items() if w in own or own in w), None)
            if its: m.set_material(k, its)
            else: lost.append(own)
        if lost: fault(f'{to}: {lost} are none of {sorted(worn)}')
        sms.remove_collisions(m)   # it falls as a box the game gives it
        s = sms.get_nanite_settings(m); s.enabled = True   # as the tree is: its leaves are drawn the same way, and a hundred metres off they cost nothing
        # The firs themselves keep their area (import_assets.py), and their materials may not be used for voxels: a bough of theirs was drawn grey from afar
        s.shape_preservation = u.NaniteShapePreservation.PRESERVE_AREA if name.startswith('SM_Fir') else u.NaniteShapePreservation.VOXELIZE; sms.set_nanite_settings(m, s, apply_changes=True)
        eal.save_loaded_asset(m, False); n += 1
        b = m.get_bounding_box(); u.log_warning(f'WW limb {m.get_name()}: {b.max.x - b.min.x:.0f} x {b.max.y - b.min.y:.0f} x {b.max.z - b.min.z:.0f} cm, wears {[x.material_interface.get_name() for x in m.static_materials if x.material_interface]}')
        if b.max.x < 60 or b.min.x < -60: fault(f'{m.get_name()} does not lie along X from its broken end: {b.min.x:.0f} to {b.max.x:.0f}')
    came.clear(); eal.delete_directory(raw)   # the plain materials that came with the file
u.log_warning(f'WW limb import done: {n} boughs, {bad} faults')
