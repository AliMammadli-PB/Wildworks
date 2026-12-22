"""Import the ambience loops of ambient_audio.py (the music is machine_audio.py's now, Tools/audio_import.py), the recordings of station_voice.py and the health bar sheet."""
import unreal as u
from pathlib import Path
root = Path(__file__).resolve().parents[1]/'Art/genesis'
tasks = []
for f, dest in [(root/'Birds.wav', '/Game/Genesis'), (root/'Leaves.wav', '/Game/Genesis'), (root/'Night.wav', '/Game/Genesis'), (root/'StationEN.flac', '/Game/Genesis'), (root/'StationTR.flac', '/Game/Genesis'), (root/'interface/HealthWolf8.png', '/Game/Genesis/UI')]:
    t = u.AssetImportTask()
    t.filename = str(f); t.destination_path = dest
    t.automated = t.replace_existing = t.save = True
    tasks.append(t)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
x = u.load_asset('/Game/Genesis/UI/HealthWolf8')
x.set_editor_property('lod_group', u.TextureGroup.TEXTUREGROUP_UI)   # never mipped down by the texture quality setting
x.set_editor_property('never_stream', True)
u.EditorAssetLibrary.save_loaded_asset(x, False)
for n in ('Birds', 'Leaves', 'Night', 'StationEN', 'StationTR', 'UI/HealthWolf8'):
    u.log_warning(f'WW ambient {n} {u.EditorAssetLibrary.does_asset_exist("/Game/Genesis/"+n)}')
