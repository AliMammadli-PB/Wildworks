"""Imports a Genesis terrain made by Art/blender/valley.py. GENESIS_MAP_NAME=Desert picks the desert; default is the valley."""
import os
import unreal as u
from pathlib import Path
NAME=os.getenv('GENESIS_MAP_NAME','Valley')
t=u.AssetImportTask()
t.filename=str(Path(__file__).resolve().parents[1]/f'Art/genesis/{NAME}.gltf')
t.destination_path='/Game/Genesis'
t.automated=t.replace_existing=t.save=True
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
sms=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
m=u.load_asset(f'/Game/Genesis/{NAME}/StaticMeshes/{NAME}')
s=sms.get_nanite_settings(m)
s.enabled=False
sms.set_nanite_settings(m,s,apply_changes=True)
sms.remove_collisions(m)
m.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
m.set_material(0,u.load_asset('/Game/Props/terrain/Materials/'+('M_Desert' if NAME=='Desert' else 'M_Terrain')))
u.EditorAssetLibrary.save_loaded_asset(m,False)
u.log_warning(f'WW terrain {NAME} imported')
