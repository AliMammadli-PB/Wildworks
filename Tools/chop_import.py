"""Imports the axe, pick and tree-felling sounds of Art/audio/chop (Tools/chop_audio.py) as /Game/Audio/chop_*."""
import unreal as u
from pathlib import Path
tasks = []
for f in sorted((Path(__file__).resolve().parents[1]/'Art/audio/chop').glob('*.flac')):
    t = u.AssetImportTask()
    t.filename = str(f); t.destination_path = '/Game/Audio'
    t.automated = t.replace_existing = t.save = True
    tasks.append(t)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
u.log_warning(f'WW chop imported {sum(u.EditorAssetLibrary.does_asset_exist("/Game/Audio/" + Path(t.filename).stem) for t in tasks)} of {len(tasks)}')
