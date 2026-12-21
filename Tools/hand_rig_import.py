"""Imports Art/genesis/GX_Hand.fbx (made by Art/blender/gloves.py) as the skinned first-person hand, /Game/Genesis/Hands/Rig.
Run after glove_import.py; needs a real renderer (no -nullrhi)."""
import unreal as u
from pathlib import Path
t = u.AssetImportTask()
t.filename, t.destination_path = str(Path(__file__).resolve().parents[1] / 'Art/genesis/GX_Hand.fbx'), '/Game/Genesis/Hands/Rig'
t.automated = t.replace_existing = t.save = True
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
glove = u.load_asset('/Game/Genesis/Hands/Materials/M_Glove')
# A game build cannot add a usage to a material: without this the skinned hand is drawn in the grey default material.
glove.set_editor_property('used_with_skeletal_mesh', True)
u.MaterialEditingLibrary.recompile_material(glove)
u.EditorAssetLibrary.save_loaded_asset(glove, False)
old = u.load_asset('/Game/Genesis/Hands/StaticMeshes/GX_Open').get_bounds()
u.log_warning(f'WW rig static hand bounds {old.origin} {old.box_extent}')
for f in u.EditorAssetLibrary.list_assets('/Game/Genesis/Hands/Rig'):
    a = u.load_asset(f)
    u.log_warning(f'WW rig {f} {type(a).__name__}')
    if isinstance(a, u.SkeletalMesh):
        mats = a.materials
        for m in mats: m.material_interface = glove
        a.set_editor_property('materials', mats)
        b = a.get_bounds()
        u.log_warning(f'WW rig bounds {b.origin} {b.box_extent}')
        u.EditorAssetLibrary.save_loaded_asset(a, False)
