"""Imports the two Quaternius Universal Animation Libraries (CC0, Art/third_party/quaternius) and UAL3, the same clips with
their arms put right, to /Game/Genesis/Arms: the mannequin, its skeleton and every animation. Once each; needs a real
renderer (no -nullrhi). -wwonly=UAL3 brings in that one alone and leaves the others as they are."""
import unreal as u
from pathlib import Path
import re
src = Path(__file__).resolve().parents[1] / 'Art/third_party/quaternius'
only = re.search(r'-wwonly=(\S+)', u.SystemLibrary.get_command_line())
only = only.group(1) if only else ''
for name in ('UAL1.fbx', 'UAL2.glb', 'UAL3.glb'):
    if not name.startswith(only):
        continue
    t = u.AssetImportTask()
    t.filename, t.destination_path = str(src / name), '/Game/Genesis/Arms/' + name[:4]
    t.automated = t.replace_existing = t.save = True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
plain = u.load_asset('/Engine/Animation/DefaultAnimBoneCompressionSettings')
for f in u.EditorAssetLibrary.list_assets('/Game/Genesis/Arms' + ('/' + only if only else ''), recursive=True):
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
# GenesisArms.cpp looks for them by these paths, and quietly takes the older clip where one is missing.
for name in ('A_TPose', 'Idle_Loop', 'Walk_Loop', 'Jog_Fwd_Loop', 'Sprint_Loop', 'Crouch_Idle_Loop', 'Crouch_Fwd_Loop', 'PickUp_Table',
             'Interact', 'Jump_Loop', 'Swim_Idle_Loop', 'Swim_Fwd_Loop'):
    if not u.EditorAssetLibrary.does_asset_exist('/Game/Genesis/Arms/UAL3/UAL3/SkeletalMeshes/UAL3' + name):
        u.log_error(f'WW arms UAL3 {name} is not where the game looks for it')
