"""Bakes the grass of Fir Vale again, at the height its ground has now, and says how many pieces stood off it before and after.
Run it after any change of the landscape. With the real ground material (plains_ground.py, not cc0).
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<full path, forward slashes>/Tools/vale_grass.py -unattended -RenderOffscreen -AllowCommandletRendering"""
import unreal as u
les = u.get_editor_subsystem(u.LevelEditorSubsystem)
assert les.load_level('/Game/Maps/FirVale')
land = next(a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors() if isinstance(a, u.Landscape))
u.log_warning(f'WWG before: {u.GenesisSession.check_grass(land)} pieces off')
assert u.GenesisSession.bake_landscape(land), 'grass not baked'
assert les.save_current_level()
u.log_warning(f'WWG after: {u.GenesisSession.check_grass(land)} pieces off, saved')
