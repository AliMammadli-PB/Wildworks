"""Bounced light in and round the houses (201: a stone front that was black in the shade). Lumen keeps the light of a model on flat cards it lays round it,
twelve at most when nobody says otherwise: enough for a stone, too few for a porch with pillars or a house of several rooms, and where no card lies nothing is thrown back.
Everything one walks into gets as many as the engine allows. Run after found_import.py; what has them already is left alone.
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/lumen_cards.py -unattended -RenderOffscreen -nosound"""
import unreal as u
eal, sms = u.EditorAssetLibrary, u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
MOST = 32
HOUSES = ('Station', 'LakeHouse', 'PlayerHouse', 'BigHouse', 'BigHouseCellar', 'IceCabin', 'IceShed', 'Lighthouse', 'ReedHut1', 'ReedHut2', 'FilterHouse',
          'MineStraight', 'MineStraight2', 'MineBend', 'MineCross', 'MineJunction', 'MineRoom', 'MineEnd', 'MineShaft', 'MineShaftUp', 'MineEntrance')
done, missing = 0, []
for name in HOUSES:
    mesh = u.load_asset(f'/Game/Genesis/Found/GX_{name}/StaticMeshes/GX_{name}') if eal.does_asset_exist(f'/Game/Genesis/Found/GX_{name}/StaticMeshes/GX_{name}') else None
    if not mesh: missing.append(name); continue
    s = sms.get_lod_build_settings(mesh, 0)
    try: had = s.get_editor_property('max_lumen_mesh_cards')
    except Exception as e: u.log_error(f'WW cards: this engine keeps them elsewhere: {e}'); break
    if had >= MOST: continue
    s.set_editor_property('max_lumen_mesh_cards', MOST); sms.set_lod_build_settings(mesh, 0, s); eal.save_loaded_asset(mesh, False); done += 1
    u.log_warning(f'WW cards {name}: {had} to {MOST}')
u.log_warning(f'WW cards: {done} models have more now, not there: {missing}')
