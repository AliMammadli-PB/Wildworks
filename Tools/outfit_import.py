"""Turns the owner's MetaHuman techwear outfit (Content/Outfits, extracted from oa_techwearoutfit.mhpkg) into an ordinary
skinned mesh the game can pose: /Game/Genesis/Outfit/Techwear. The cloth simulation is left behind.
To convert afresh, delete Content/Genesis/Outfit/Techwear.uasset first.
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<full path, forward slashes>/Tools/outfit_import.py -unattended"""
import unreal as u
eal = u.EditorAssetLibrary
mesh = u.load_asset('/Game/Genesis/Outfit/Techwear') or u.AssetToolsHelpers.get_asset_tools().create_asset('Techwear', '/Game/Genesis/Outfit', u.SkeletalMesh, None)
assert u.GenesisSession.export_outfit(u.load_asset('/Game/Outfits/techwearOutfit/OA_techwearOutfit'), mesh,
                                      u.load_asset('/Game/Outfits/techwearOutfit/techwearOutfit/Meshes/metahuman_base_skel')), 'export failed'
eal.save_loaded_asset(mesh, False)
b = mesh.get_bounds()
u.log_warning(f'WWO skeleton={mesh.skeleton.get_name() if mesh.skeleton else None} extent={b.box_extent} slots={len(mesh.materials)}')
