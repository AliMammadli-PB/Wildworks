"""The birches' new bark (Art/blender/species.py, birch_picture) into the game: only the two pictures inside Art/genesis/found/GX_Tree_Birch*.glb, put in the
place of the old ones, so that the trees keep their sockets, their hulls and their materials. Nothing has to run after it.
Only for birches whose meshes came in after 27 December 2026. Since then the lowest .3 of the picture is the dark foot, and the wood is laid out on it anew (species.py, bark_v): on the older meshes the
foot would come back as a black belt every 110 cm. For the change itself run found_import, not this. It therefore does nothing unless told -wwnewmesh.
UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<full path>/Tools/birch_bark.py -wwnewmesh -unattended -RenderOffscreen"""
import json, struct, tempfile
import unreal as u
from pathlib import Path
SRC, FOUND = Path(__file__).resolve().parents[1] / 'Art/genesis/found', '/Game/Genesis/Found'
reg, eal, tools = u.AssetRegistryHelpers.get_asset_registry(), u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
KEEP, done = ('srgb', 'compression_settings', 'flip_green_channel', 'lod_group', 'virtual_texture_streaming'), 0
say = lambda t: u.log_warning('WWK birch: ' + t)
if '-wwnewmesh' not in u.SystemLibrary.get_command_line().lower(): raise SystemExit(u.log_error('WWK birch: NOT DONE. The new picture fits only meshes brought in with it: run found_import, or this with -wwnewmesh if they are in already'))
for f in sorted(SRC.glob('GX_Tree_Birch*.glb')):
    p = f.read_bytes(); assert len(p) > 1e4, f'{f.name} is only a pointer: git lfs pull'
    n = struct.unpack('<I', p[12:16])[0]; j = json.loads(p[20:20 + n]); body = p[28 + n:]
    old = {str(d.asset_name).lower(): d for d in reg.get_assets_by_path(f'{FOUND}/{f.stem}', recursive=True) if str(d.asset_class_path.asset_name) == 'Texture2D'}
    for i in j['images']:
        if not i['name'].startswith('tree_birch_'): continue
        d = next((d for k, d in old.items() if k.endswith(i['name'])), None)
        if not d: say(f'NOT DONE {f.stem}: no {i["name"]} among {sorted(old)}'); continue
        t = d.get_asset(); was = {k: t.get_editor_property(k) for k in KEEP}; v = j['bufferViews'][i['bufferView']]; at = v.get('byteOffset', 0)
        pic = Path(tempfile.mkdtemp()) / f'{d.asset_name}.jpg'; pic.write_bytes(body[at:at + v['byteLength']])
        k = u.AssetImportTask(); k.filename, k.destination_path, k.destination_name = str(pic), str(d.package_path), str(d.asset_name); k.automated = k.replace_existing = True; k.save = False; tools.import_asset_tasks([k])
        t = u.load_asset(str(d.package_name)); [t.set_editor_property(a, b) for a, b in was.items()]; eal.save_loaded_asset(t, False)
        wide = t.blueprint_get_size_x(); done += wide == 2048; say(f'{d.package_name}: {wide} wide, {was}')
say(f'done: {done} of 6')
