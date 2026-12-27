"""Puts the stones that stand up from the island's ground into the map: remakes M_IslandGround and its grass types (Tools/island_ground.py) with the ground
pictures that are in the project already, then bakes the grass and footstep maps of /Game/Maps/Island again and saves it. A game run takes only what lies baked in the map.
Before it: Tools/found_import.py (GX_Shingle*, GX_Scree*). It takes the place of island_surfaces.py, island_ground.py and island_build.py where only the grass has changed.
  -wwbakeonly   leaves the material and the types as they are and bakes the map alone
It writes: Genesis/Island/M_IslandGround, GT_Isle*, Genesis/Plains/PM_*, Maps/Island.
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<full path, forward slashes>/Tools/island_grass.py -unattended -RenderOffscreen -AllowCommandletRendering"""
import sys
from pathlib import Path
import unreal as u
sys.path.insert(0, str(Path(__file__).resolve().parent))
import island_ground as isle

def there(path): a = u.load_asset(path); assert a, f'{path} is missing'; return a
def kept(again=False):   # the arrays and maps as they lie in the project, nothing imported
    return dict({k: there(f'{isle.DEST}/TA_Ground_{k}') for k in ('c', 'n', 'arh')}, ground1=there(f'{isle.DEST}/ground1'), ground2=there(f'{isle.DEST}/ground2'), **isle.level(), noise=there('/Game/Genesis/Plains/GroundNoise'))
for n in [f'GX_Shingle{k}' for k in range(1, 8)] + [f'GX_Scree{k}' for k in range(1, 6)]: there(f'/Game/Genesis/Found/{n}/StaticMeshes/{n}')
if '-wwbakeonly' not in u.SystemLibrary.get_command_line().lower():
    isle.pictures = kept; isle.make()
for n in ('IsleShingle', 'IsleScree'):
    v = there(f'{isle.DEST}/GT_{n}').get_editor_property('grass_varieties'); assert v and all(k.get_editor_property('grass_mesh') for k in v), f'GT_{n} has no models'
    u.log_warning(f'WWI GT_{n}: {len(v)} models')
les = u.get_editor_subsystem(u.LevelEditorSubsystem)
assert les.load_level('/Game/Maps/Island')
land = next(a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors() if isinstance(a, u.Landscape))
assert u.GenesisSession.bake_landscape(land), 'grass not baked'
assert les.save_current_level()
u.log_warning('WWI the grass of the island is baked and saved')
