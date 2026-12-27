"""Do materials compile as they lie on the disk? While a script sets node after node the engine tries half-made ones too, and says "Failed to compile Material"
each time; what counts is the one that was saved. This loads them in an editor of its own and asks for their shaders, so every such line in its log is a true one.
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/mat_check.py -unattended -RenderOffscreen -nosound
  -wwmat=/Game/A/M_One,/Game/B/M_Two   these; without it the ground, the vale and the water of the island, the bark, the leaves and the timber
Look for "WW material" in the log; "WW material BAD" is a fault."""
import re
import unreal as u
ISLE = ['Genesis/Island/M_IslandGround', 'Genesis/Plains/M_ValeOnIsland', 'Genesis/Plains/M_PlainsGround', 'Genesis/Island/M_Sea', 'Genesis/Island/M_Lake', 'Genesis/Island/M_Stone',
        'Genesis/Found/Base/M_FoundLeaf', 'Genesis/Found/Base/M_FoundBark', 'Genesis/Found/M_GroundCover', 'Genesis/Found/Base/M_Timber', 'Genesis/People/M_Person', 'Genesis/People/M_PersonHair']
told = re.search(r'-wwmat=([^\s"]+)', u.SystemLibrary.get_command_line())
bad = 0
for path in told[1].split(',') if told else ['/Game/' + n for n in ISLE]:
    m = u.load_asset(path) if u.EditorAssetLibrary.does_asset_exist(path) else None
    n = u.MaterialEditingLibrary.get_statistics(m).num_pixel_shader_instructions if m else 0   # it waits for the shaders
    if n < 50: bad += 1; u.log_error(f'WW material BAD {path}: {"is not there" if not m else f"{n} instructions, it does not compile"}')
    else: u.log_warning(f'WW material {path}: {n} instructions')
u.log_warning(f'WW material: done, {bad} bad')
