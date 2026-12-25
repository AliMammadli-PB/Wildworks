"""Import the recorded lines (Art/genesis/tale, by talk_voices.py; Art/genesis/self, Ali) and what machine_audio.py made (Art/genesis/machine):
  UnrealEditor-Cmd Wildworks.uproject -run=pythonscript -script=<repo>/Tools/audio_import.py"""
import sys
import unreal as u
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from since import due
root = Path(__file__).resolve().parents[1] / 'Art/genesis'
files = [(f, '/Game/Genesis/Tale') for f in sorted((root / 'tale').glob('*.flac'))] + [(f, '/Game/Genesis') for f in sorted((root / 'machine').glob('*.flac'))]
files += [(f, '/Game/Genesis/Self') for f in sorted((root / 'self').glob('*.flac'))]   # Ali (Tools/self_lines.py)
files += [(f, '/Game/Genesis/Coach') for f in sorted((root / 'coach').glob('*.flac'))]  # the robot in the analysis of a chess game (Tools/coach_voice.py)
tasks = []
for f, where in files:
    if not due(f): continue
    t = u.AssetImportTask()
    t.filename, t.destination_path = str(f), where
    t.automated = t.replace_existing = t.save = True
    tasks.append(t)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for path in u.EditorAssetLibrary.list_assets('/Game/Genesis/Tale', False):   # what is not spoken any more goes out of the game too
    name = path.split('/')[-1].split('.')[0]
    if not (root / f'tale/{name}.flac').exists(): u.EditorAssetLibrary.delete_asset(path); u.log_warning(f'WW audio: {name} is gone')
for lang in ('EN', 'AZ', 'TR'): u.EditorAssetLibrary.delete_asset(f'/Game/Genesis/Station{lang}')   # the observatory plays Ali's old night now
missing = [f.stem for f, where in files if not isinstance(u.load_asset(f'{where}/{f.stem}'), u.SoundWave)]
u.log_warning(f'WW audio: {len(files) - len(missing)} of {len(files)} imported, missing: {missing}')
