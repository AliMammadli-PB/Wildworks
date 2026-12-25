"""Imports the steel frame, plates, dials and lamps of the factory window (Art/genesis/ledger/*.png, drawn in Blender by the designer)."""
import unreal as u
from pathlib import Path
tasks=[]
for f in sorted((Path(__file__).resolve().parents[1]/'Art/genesis/ledger').glob('*.png')):
    t=u.AssetImportTask()
    t.filename=str(f); t.destination_path='/Game/Genesis/UI'
    t.automated=t.replace_existing=t.save=True
    tasks.append(t)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for t in tasks:
    x=u.load_asset('/Game/Genesis/UI/'+Path(t.filename).stem)
    x.set_editor_property('lod_group',u.TextureGroup.TEXTUREGROUP_UI)
    x.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_EDITOR_ICON)
    x.set_editor_property('never_stream',True)
    if x.blueprint_get_size_x() in (128,512): x.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)   # dials and lamps are drawn at a third of their size
    u.EditorAssetLibrary.save_loaded_asset(x,False)
    u.log_warning(f'WW ledger {x.get_path_name()}')
