"""Imports what Tools/real_audio.py cut (Art/audio/real/*.flac): Loop* over the machines' synthesised loops in /Game/Genesis (Fire and Wind too),
everything else into /Game/Audio. The loops go round without end."""
import sys
import unreal as u
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from since import due
tasks = []
for f in sorted((Path(__file__).resolve().parents[1]/'Art/audio/real').glob('*.flac')):
    if not due(f): continue
    t = u.AssetImportTask()
    t.filename = str(f); t.destination_path = '/Game/Genesis' if f.stem.startswith('Loop') or f.stem in ('Fire', 'Wind') else '/Game/Audio'
    t.automated = t.replace_existing = t.save = True
    tasks.append(t)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
there = 0
for t in tasks:
    path = f'{t.destination_path}/{Path(t.filename).stem}'
    wave = u.load_asset(path) if u.EditorAssetLibrary.does_asset_exist(path) else None
    if not wave: u.log_error(f'WW not imported: {path}'); continue
    there += 1
    if wave.get_name().startswith(('Loop', 'Fire', 'Wind', 'stream_', 'wind_', 'sea_', 'ship_creak', 'ship_engine', 'rain')):
        wave.set_editor_property('looping', True); u.EditorAssetLibrary.save_loaded_asset(wave)
u.log_warning(f'WW real sounds imported {there} of {len(tasks)}')
