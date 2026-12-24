"""Bakes the grass and footstep maps of /Game/Maps/Island again and saves the map: needed after a grass type is added to Tools/island_ground.py, since a game
run takes only what lies baked in the map. Nothing else of the map changes. Tools/island_build.py does the same at its end, so after that one this is not needed.
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<full path, forward slashes>/Tools/island_grass.py -unattended -RenderOffscreen -AllowCommandletRendering"""
import unreal as u
les = u.get_editor_subsystem(u.LevelEditorSubsystem)
sorts = [f'/Game/Genesis/Island/GT_{n}' for n in ('IsleShingle', 'IsleScree')]
for s in sorts:
    g = u.load_asset(s); assert g, f'{s} is missing: run found_import.py and island_ground.py first'
    v = g.get_editor_property('grass_varieties'); assert v and all(k.get_editor_property('grass_mesh') for k in v), f'{s} has no models'
    u.log_warning(f'WWI {s}: {len(v)} models')
assert les.load_level('/Game/Maps/Island')
land = next(a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors() if isinstance(a, u.Landscape))
assert u.GenesisSession.bake_landscape(land), 'grass not baked'
assert les.save_current_level()
u.log_warning('WWI the grass of the island is baked and saved')
