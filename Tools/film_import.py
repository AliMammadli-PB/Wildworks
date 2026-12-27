"""Brings the sounds and the still pictures of the films into the game: whatever of these there is in Art/film/cut goes to /Game/Genesis/Film.
  Sound_<name>.wav or .flac    the sound of a film without its words (Opening, Light, End1 to End4), Still_<name>.png or .jpg what is shown if its picture will not play
  FilmAZ.wav, FilmEN.wav, FilmTR.wav    the short opening film of 0.8.0 and 0.9.0 (Tools/film/cut.py)
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/film_import.py -unattended -RenderOffscreen -nosound
The pictures that move are not imported: Content/Movies/<name>.mp4 is played as it is and staged beside the packages (Config/DefaultGame.ini)."""
import sys
import unreal as u
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from since import due   # -wwsince=<commit>: only what changed
CUT = Path(__file__).resolve().parents[1] / 'Art/film/cut'
found = sorted(f for f in CUT.glob('*') if f.suffix in ('.wav', '.flac', '.png', '.jpg') and (f.stem.startswith(('Sound_', 'Still_')) or f.stem in ('FilmAZ', 'FilmEN', 'FilmTR')))
assert found, f'nothing in {CUT}'
for f in filter(due, found):
    t = u.AssetImportTask(); t.filename, t.destination_path = str(f), '/Game/Genesis/Film'; t.automated = t.replace_existing = t.save = True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]); a = u.load_asset(f'/Game/Genesis/Film/{f.stem}'); assert a, f
    if isinstance(a, u.SoundWave):
        try: a.set_editor_property('loading_behavior', u.SoundWaveLoadingBehavior.FORCE_INLINE); u.EditorAssetLibrary.save_loaded_asset(a, False)   # it starts with the picture, not a moment later
        except Exception as e: u.log_warning(f'WW film sound: {e}')
        u.log_warning(f'WW film sound {f.stem}: {a.get_editor_property("duration"):.1f} s')
    else:
        a.set_editor_property('never_stream', True); a.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_BC7)   # skies and mist: no bands
        a.set_editor_property('mip_gen_settings', u.TextureMipGenSettings.TMGS_NO_MIPMAPS); u.EditorAssetLibrary.save_loaded_asset(a, False)
        u.log_warning(f'WW film still {f.stem}')
