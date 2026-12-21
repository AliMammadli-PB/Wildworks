"""Imports Nox Sound's Essentials footsteps (CC0), picked and converted to 16 bit mono into Art/audio/nox, as /Game/Audio/nox_*.
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=Tools/nox_import.py -unattended"""
import unreal as u
from pathlib import Path
tasks = []
for f in sorted((Path(__file__).resolve().parents[1]/'Art/audio/nox').glob('*.wav')):
    t = u.AssetImportTask()
    t.filename = str(f); t.destination_path = '/Game/Audio'
    t.automated = t.replace_existing = t.save = True
    tasks.append(t)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
u.log_warning(f'WW nox imported {sum(u.EditorAssetLibrary.does_asset_exist("/Game/Audio/" + Path(t.filename).stem) for t in tasks)} of {len(tasks)}')
