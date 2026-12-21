"""Imports the two Quaternius Universal Animation Libraries (CC0, Art/third_party/quaternius) to /Game/Genesis/Arms:
the mannequin, its skeleton and every animation. Run once; needs a real renderer (no -nullrhi)."""
import unreal as u
from pathlib import Path
src = Path(__file__).resolve().parents[1] / 'Art/third_party/quaternius'
for name in ('UAL1.fbx', 'UAL2.glb'):
    t = u.AssetImportTask()
    t.filename, t.destination_path = str(src / name), '/Game/Genesis/Arms/' + name[:4]
    t.automated = t.replace_existing = t.save = True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
plain = u.load_asset('/Engine/Animation/DefaultAnimBoneCompressionSettings')
for f in u.EditorAssetLibrary.list_assets('/Game/Genesis/Arms', recursive=True):
    a = u.load_asset(f)
    extra = ''
    if isinstance(a, u.AnimSequence):
        # The pack's own note: the default ACL compression makes some of these jitter.
        a.set_editor_property('bone_compression_settings', plain)
        u.EditorAssetLibrary.save_loaded_asset(a, False)
        extra = f'{a.get_play_length():.2f}s {a.get_skeleton().get_path_name()}'
    if isinstance(a, u.SkeletalMesh):
        b = a.get_bounds(); extra = f'bounds {b.origin} {b.box_extent} skeleton {a.skeleton.get_path_name()}'
    u.log_warning(f'WW arms {f} {type(a).__name__} {extra}')
