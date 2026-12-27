"""Brings into the game, over what is there, only the files that Tools/level_audio.py has set right (Tools/level_audio.json):
  UnrealEditor-Cmd Wildworks.uproject -run=pythonscript -script=<repo>/Tools/level_import.py
import_assets.py passes by a sound of Art/audio/*.wav that the game already has, and nox_import.py brings in all of its own: this is why there is one more."""
import json
import unreal as u
from pathlib import Path
root = Path(__file__).resolve().parents[1]
tasks = []
for name in json.loads((root / 'Tools/level_audio.json').read_text()):
    f = root / name
    t = u.AssetImportTask()
    t.filename = str(f)
    t.destination_path = {'self': '/Game/Genesis/Self', 'tale': '/Game/Genesis/Tale'}.get(f.parent.name, '/Game/Audio')
    t.automated = t.replace_existing = t.save = True
    tasks.append(t)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
there = 0
for t in tasks:
    path = f'{t.destination_path}/{Path(t.filename).stem}'
    wave = u.load_asset(path) if u.EditorAssetLibrary.does_asset_exist(path) else None
    if isinstance(wave, u.SoundWave): there += 1
    else: u.log_error(f'WW not imported: {path}')
u.log_warning(f'WW levelled sounds imported {there} of {len(tasks)}')
