"""Import what tale_voice.py and machine_audio.py made (Art/genesis/tale, Art/genesis/machine) and the observatory's recordings:
  UnrealEditor-Cmd Wildworks.uproject -run=pythonscript -script=<repo>/Tools/audio_import.py"""
import unreal as u
from pathlib import Path
root = Path(__file__).resolve().parents[1] / 'Art/genesis'
files = [(f, '/Game/Genesis/Tale') for f in sorted((root / 'tale').glob('*.flac'))] + [(f, '/Game/Genesis') for f in sorted((root / 'machine').glob('*.flac'))]
files += [(root / f'Station{lang}.flac', '/Game/Genesis') for lang in ('EN', 'AZ', 'TR')]
files += [(f, '/Game/Genesis/Self') for f in sorted((root / 'self').glob('*.flac'))]   # Ilkin (Tools/self_lines.py)
tasks = []
for f, where in files:
    t = u.AssetImportTask()
    t.filename, t.destination_path = str(f), where
    t.automated = t.replace_existing = t.save = True
    tasks.append(t)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for path in u.EditorAssetLibrary.list_assets('/Game/Genesis/Tale', False):   # what is not spoken any more goes out of the game too
    name = path.split('/')[-1].split('.')[0]
    if not (root / f'tale/{name}.flac').exists(): u.EditorAssetLibrary.delete_asset(path); u.log_warning(f'WW audio: {name} is gone')
missing = [f.stem for f, where in files if not isinstance(u.load_asset(f'{where}/{f.stem}'), u.SoundWave)]
u.log_warning(f'WW audio: {len(files) - len(missing)} of {len(files)} imported, missing: {missing}')
