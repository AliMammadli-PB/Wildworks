"""Run via UnrealEditor-Cmd -run=pythonscript -script=.../genesis_import.py."""
import unreal as u
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'Art/genesis'
tasks=[]
for f in [root/'FieldKit.gltf',*(w for w in root.glob('*.wav') if w.stem!='Wind')]:   # the wind is a recording now: real_import.py
    t=u.AssetImportTask()
    t.filename,t.destination_path=str(f),'/Game/Genesis'
    t.automated=t.replace_existing=t.save=True
    tasks.append(t)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
sms=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
for f in u.EditorAssetLibrary.list_assets('/Game/Genesis'):
    if '/StaticMeshes/' not in f: continue
    m=u.load_asset(f)
    s=sms.get_nanite_settings(m)
    if s.enabled:
        s.enabled=False
        sms.set_nanite_settings(m,s,apply_changes=True)
    sms.remove_collisions(m)
    m.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    u.EditorAssetLibrary.save_loaded_asset(m,False)
    u.log_warning(f'{m.get_path_name()} {m.get_bounds()}')
