"""Brings Art/genesis/camp (Art/blender/camp.py, Tools/camp_audio.py) into the game: the models in /Game/Genesis/CampKit,
their icons, the fire's sound and its material M_Flame. Needs a renderer:
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/camp_import.py -unattended -RenderOffscreen -nosound
Then run Tools/genesis_catalog.py the same way (it holds what these things cost)."""
import unreal as u
from pathlib import Path
src = Path(__file__).resolve().parents[1] / 'Art/genesis/camp'
lib, tools, eal = u.MaterialEditingLibrary, u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary

def bring(f, where):
    t = u.AssetImportTask()
    t.filename, t.destination_path = str(f), where
    t.automated = t.replace_existing = t.save = True
    tools.import_asset_tasks([t])

bring(src / 'CampKit.glb', '/Game/Genesis')
bring(src / 'Fire.wav', '/Game/Genesis')
for f in sorted(src.glob('Icon_*.png')):
    bring(f, '/Game/Genesis/UI')
    x = u.load_asset('/Game/Genesis/UI/' + f.stem)
    x.set_editor_property('lod_group', u.TextureGroup.TEXTUREGROUP_UI); x.set_editor_property('never_stream', True)
    eal.save_loaded_asset(x, False)

# The flame's material is made by Tools/air_fx.py.
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent)); import air_fx; air_fx.flame()
m = u.load_asset('/Game/Genesis/M_Flame')

sms = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
for name in ('Campfire', 'Bed', 'Lamp', 'Lantern', 'Flame', 'Seep'):
    mesh = u.load_asset(f'/Game/Genesis/CampKit/StaticMeshes/GX_{name}')
    assert isinstance(mesh, u.StaticMesh), name
    s = sms.get_nanite_settings(mesh)
    if s.enabled: s.enabled = False; sms.set_nanite_settings(mesh, s, apply_changes=True)
    sms.remove_collisions(mesh)
    mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag', u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    if name == 'Flame': mesh.set_material(0, m)
    eal.save_loaded_asset(mesh, False)
    u.log_warning(f'WW camp {name}: {mesh.get_bounds().box_extent}, {mesh.get_num_sections(0)} parts')
u.log_warning('WW camp import done')
