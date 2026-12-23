"""Brings the opening film's sound into the game: Art/film/cut/FilmAZ.wav, FilmEN.wav and FilmTR.wav (Tools/film/cut.py) to /Game/Genesis/Film.
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/film_import.py -unattended -RenderOffscreen -nosound
The picture is not imported: Content/Movies/Opening.mp4 is played as it is and staged beside the packages (Config/DefaultGame.ini)."""
import unreal as u
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
for lang in ('AZ', 'EN', 'TR'):
    f = ROOT / f'Art/film/cut/Film{lang}.wav'; assert f.exists() and f.stat().st_size > 1e6, f'{f} is missing: python3 Tools/film/cut.py'
    t = u.AssetImportTask(); t.filename, t.destination_path = str(f), '/Game/Genesis/Film'; t.automated = t.replace_existing = t.save = True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]); w = u.load_asset(f'/Game/Genesis/Film/Film{lang}'); assert w, lang
    try: w.set_editor_property('loading_behavior', u.SoundWaveLoadingBehavior.FORCE_INLINE); u.EditorAssetLibrary.save_loaded_asset(w, False)   # it starts with the picture, not a moment later
    except Exception as e: u.log_warning(f'WW film sound: {e}')
    u.log_warning(f'WW film sound {lang}: {w.get_editor_property("duration"):.1f} s')
