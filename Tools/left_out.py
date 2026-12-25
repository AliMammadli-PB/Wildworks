"""What the public game leaves out (docs/ASSET_LICENSES.md, "Left out of the public game"): reads who still needs any of it.
    UnrealEditor-Cmd Wildworks.uproject -run=pythonscript -script=Tools/left_out.py -unattended -nullrhi
Writes nothing but Saved/left_out.txt: for each folder its packages, and those outside the list that refer to them. A folder nobody refers to
can stand in DirectoriesToNeverCook (Config/DefaultGame.ini) without anything missing in the game."""
import os
import unreal as u

OUT = ['/Game/Genesis/Hands/Rig', '/Game/Genesis/Hands/StaticMeshes', '/Game/Genesis/Hands/Materials', '/Game/Genesis/Hands/Textures', '/Game/Genesis/Field/Rig',
       '/Game/Genesis/Outfit', '/Game/Outfits', '/Game/EditableCharacters', '/Game/OWUI', '/Game/Materials', '/Game/Meshes', '/Game/Textures',
       '/Game/Audio/Aud_Source', '/Game/Audio/Soundscape', '/Game/Audio/Metasounds', '/Game/Audio/Metasound_Presets', '/Game/Audio/Attenuation',
       '/Game/Audio/AudioModulation', '/Game/Audio/Effects', '/Game/Audio/Sound_Classes', '/Game/Audio/Submix', '/Game/Effects', '/Game/Custom', '/Game/MSPresets']
reg = u.AssetRegistryHelpers.get_asset_registry()
reg.search_all_assets(True)
hard = u.AssetRegistryDependencyOptions(include_soft_package_references=False, include_hard_package_references=True, include_searchable_names=False,
                                        include_soft_management_references=False, include_hard_management_references=False)
lines = []
for folder in OUT:
    packs = sorted({str(a.package_name) for a in reg.get_assets_by_path(folder, True)})
    needed = {}
    for p in packs:
        for r in reg.get_referencers(p, hard) or []:
            if not str(r).startswith(folder + '/'):
                needed.setdefault(p, []).append(str(r))
    lines.append(f'{folder}: {len(packs)} packages, {len(needed)} of them needed from outside')
    for p, by in sorted(needed.items()):
        lines.append(f'    {p}  <-  {", ".join(sorted(by)[:6])}{" and %d more" % (len(by) - 6) if len(by) > 6 else ""}')
text = '\n'.join(lines)
open(os.path.join(u.Paths.project_saved_dir(), 'left_out.txt'), 'w', encoding='utf-8').write(text)
u.log('left_out:\n' + text)
