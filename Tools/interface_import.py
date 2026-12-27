"""Import the wolf emblem, inventory atlas, forest loading art the signs of the compass, and the pieces of the pack windows (Art/blender/pack_ui.py)."""
import unreal as u
from pathlib import Path
tasks=[]
ART=Path(__file__).resolve().parents[1]/'Art/genesis'
for f in sorted([*(ART/'interface').glob('*.png'),*(ART/'ui/glyphs').glob('*.png'),*(ART/'pack').glob('*.png')]):
    t=u.AssetImportTask()
    t.filename=str(f); t.destination_path='/Game/Genesis/UI'
    t.automated=t.replace_existing=t.save=True
    tasks.append(t)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for t in tasks:
    x=u.load_asset('/Game/Genesis/UI/'+Path(t.filename).stem)
    x.set_editor_property('lod_group',u.TextureGroup.TEXTUREGROUP_UI)   # never mipped down by the texture quality setting
    x.set_editor_property('never_stream',True)
    if x.get_name().startswith(('Glyph_','Icon_Pack','Vitals')): x.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_EDITOR_ICON)   # thin white lines and dark, even steel: blocks would show
    u.EditorAssetLibrary.save_loaded_asset(x,False)
    u.log_warning(f'WW ui {x.get_path_name()}')

