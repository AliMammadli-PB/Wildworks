"""The sounds of the forge and of steps on rock and in water (Art/genesis/mining) to /Game/Audio."""
import unreal as u
from pathlib import Path
for f in (Path(__file__).resolve().parents[1] / 'Art/genesis/mining').glob('*.wav'):
    t = u.AssetImportTask(); t.filename, t.destination_path = str(f), '/Game/Audio'; t.automated = t.replace_existing = t.save = True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]); u.log_warning('MINING ' + str(t.imported_object_paths))
