"""Imports Art/genesis/Hands.gltf (made by Art/blender/hands.py) into /Game/Genesis/Hands. Needs a real renderer (no -nullrhi)."""
import unreal as u
from pathlib import Path
# A re-import keeps an existing material, and the one from the first hand model still pointed at that model's texture
# (black around its islands), which showed as black patches on the new hands. Start from nothing each time.
for old in ('/Game/Genesis/Hands/Materials/GX_skin', '/Game/Genesis/Hands/Textures/new_diff'):
    if u.EditorAssetLibrary.does_asset_exist(old): u.log_warning(f'WW removed {old} {u.EditorAssetLibrary.delete_asset(old)}')
t = u.AssetImportTask()
t.filename, t.destination_path = str(Path(__file__).resolve().parents[1] / 'Art/genesis/Hands.gltf'), '/Game/Genesis'
t.automated = t.replace_existing = t.save = True
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
sms = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
for f in u.EditorAssetLibrary.list_assets('/Game/Genesis/Hands'):
    a = u.load_asset(f)
    if isinstance(a, u.StaticMesh):
        sms.remove_collisions(a)
        # No Nanite for the hands: their imported skin material has no Nanite usage flag, so the game drew them with the
        # grey default material. Three small meshes right at the camera gain nothing from it anyway.
        n = sms.get_nanite_settings(a); n.enabled = False; sms.set_nanite_settings(a, n, True)
        u.log_warning(f'WW nanite {f} {sms.get_nanite_settings(a).enabled}')
        u.EditorAssetLibrary.save_loaded_asset(a, False)
    u.log_warning(f'WW hands {f}')
